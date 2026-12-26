local _, A = ...
local prefix, channel = "McLock1", "McAwesomeLocks"
local searchWindow, updateInterval = 30, 3
local replyWait = 3
local function canOpen(effective, boxID)
    if not effective or effective <= 0 then return false end
    if boxID == 0 then return true end
    local need = A.required[boxID]
    return need ~= nil and effective >= need
end
local function hidden(value)
    return issecretvalue and issecretvalue(value)
end

local separator = Constants and Constants.CharacterNameSeparatorConsts
separator = separator and separator.CHARACTERNAME_SURNAME_SEPARATOR or " "
if separator == "" then separator = " " end

local function displayName(name)
    if hidden(name) or type(name) ~= "string" or name == "" then return end
    local base = name:match("^[^-]+")
    if not base then return end
    local first = base:find(separator,1,true)
    if first then return base:sub(1,first-1).." "..base:sub(first+#separator) end
    return base
end

local function playerName()
    local full = GetUnitName and displayName(GetUnitName("player"))
    if full and full:find(" ",1,true) then return full end
    -- Forever returns the surname as the second value of UnitName.
    local first,surname = UnitName("player")
    first = displayName(first)
    if first and not first:find(" ",1,true) and not hidden(surname) and type(surname) == "string" and surname ~= "" then
        return first.." "..surname
    end
    return first or full
end

-- Forever channel messages may use Name-Realm while addon whispers use Name Surname.
local function identity(sender, guid)
    if hidden(sender) or hidden(guid) or type(sender) ~= "string" or sender == "" then return end
    if guid and guid ~= "" and guid == UnitGUID("player") then return end
    local name, realm = sender:match("^([^-]+)%-?(.*)$")
    name = displayName(name)
    if not name then return end
    if guid and guid ~= "" and GetPlayerInfoByGUID then
        local _, _, _, _, _, full, home = GetPlayerInfoByGUID(guid)
        full = displayName(full)
        if full and full:find(" ",1,true) then name = full end
        if not hidden(home) and home and home ~= "" then realm = home end
    end
    local localRealm = GetNormalizedRealmName and GetNormalizedRealmName()
    if not localRealm or localRealm == "" then localRealm = (GetRealmName and GetRealmName()) or "" end
    localRealm = localRealm:gsub("%s",""):lower()
    realm = realm:gsub("%s",""):lower()
    local short = name:match("^%S+")
    if not short then return end
    local player = playerName()
    if player and (player == name or (name == short and player:match("^%S+") == short)) and
        (realm == "" or realm == localRealm) then return end
    if realm == localRealm then realm = "" end
    local key = short:lower().."-"..realm
    if realm ~= "" and not sender:find("-",1,true) then sender = name.."-"..realm end
    return key, name, sender
end

local function channelID()
    local number = GetChannelName and GetChannelName(channel)
    if type(number) == "number" and number > 0 then return number end
end

local function send(message, target, route)
    if not C_ChatInfo or not C_ChatInfo.SendAddonMessage then return false end
    local ok, result = pcall(C_ChatInfo.SendAddonMessage, prefix, message, route or "WHISPER", target)
    local results = Enum and Enum.SendAddonMessageResult
    return ok and (result == nil or result == true or result == 0 or (results and result == results.Success))
end

local function busy()
    return A.combat or InCombatLockdown()
end

local function available()
    return A.duty and not busy() and channelID() and
        not (UnitIsAFK and UnitIsAFK("player")) and
        not (UnitIsDeadOrGhost and UnitIsDeadOrGhost("player"))
end

function A:LocalRogue(map,x,y)
    if not map or not available() or self.incoming or self.accepted or self.outgoing then return end
    local effective,rank = self:Skill()
    if not canOpen(effective, self.box and self.box.id or 0) then return end
    local name = playerName()
    if not name then return end
    return {name=name, rank=rank, effective=effective, x=x, y=y, distance=0, isPlayer=true}
end

local function canInvite()
    return not IsInGroup() or UnitIsGroupLeader("player") or UnitIsGroupAssistant("player")
end

local function validPoint(x, y)
    return x and y and x <= 10000 and y <= 10000 and x+y > 0
end

function A:Connect()
    if not C_ChatInfo or not C_ChatInfo.RegisterAddonMessagePrefix then return end
    self.connected = C_ChatInfo.RegisterAddonMessagePrefix(prefix) ~= false
end

function A:Join()
    if channelID() then return true end
    if self.joining then return end
    local join = JoinTemporaryChannel or JoinChannelByName
    if not join or busy() or not pcall(join, channel) then
        self.status = "Cannot join McAwesomeLocks. Check your chat channels."
        return
    end
    if channelID() then return true end
    self.joining = GetTime()+10
    self.status = "Joining McAwesomeLocks..."
end

function A:ClearSearch()
    self.pendingSearch = nil
    if self.query then
        for _, rogue in pairs(self.rogues) do
            if not self.outgoing or self.outgoing.key ~= rogue.key then
                self:Reply(rogue,"X")
            end
        end
    end
    self.rogues, self.query = {}, nil
    self.page = 1
end

function A:Withdraw()
    for _, offer in pairs(self.offers or {}) do self:Reply(offer,"X") end
    self.offers = {}
end

function A:Cancel()
    local request = self.outgoing or self.incoming or self.accepted
    if not request then return end
    self:Reply(request,"X")
    self.rogues[request.key] = nil
    self.outgoing, self.incoming, self.accepted = nil,nil,nil
    self.status = "Request cleared."
    self:Refresh()
end

function A:CheckZone()
    local map,x,y = self:Location()
    if self.map ~= map then
        self:Withdraw()
        self:Cancel()
        self:ClearSearch()
        self.map = map
        self.status = map and self.searchPrompt or "Waiting for a valid zone position."
    end
    return map,x,y
end

function A:StopDuty()
    self:Withdraw()
    if self.incoming or self.accepted then self:Cancel() end
    self.duty = nil
    self.status = "Off duty."
    self:Refresh()
end

function A:ToggleDuty()
    if self.duty then return self:StopDuty() end
    if busy() or not self:Skill() or not self:CheckZone() then
        self.status = "Requires Lockpicking skill and a valid location outside combat."
    elseif self.connected and self:Join() then
        self.duty = true
        self.status = "Available. Your rank and position are shared with matching searches."
    end
    self:Refresh()
end

-- Only contact members of our own channel, and skip rogues already updating us.
local function roster()
    if not GetNumDisplayChannels or not GetChannelDisplayInfo or not C_ChatInfo.GetChannelRosterInfo then return end
    for index=1,GetNumDisplayChannels() or 0 do
        local name,header,_,_,count = GetChannelDisplayInfo(index)
        if not hidden(name) and type(name)=="string" and name:lower()==channel:lower() and
            not hidden(header) and not header and not hidden(count) and type(count)=="number" and count > 0 then
            return index,count
        end
    end
end

function A:StartWhisperSearch(q)
    q.fallbackAt = nil
    local index,count = roster()
    if index then
        q.roster = {index=index,count=count,cursor=1}
    end
    if not next(self.rogues) then
        if index then
            self.status = "Checking for available rogues..."
        elseif q.echo then
            self.status = "Channel search received. No rogue replies yet. Roster unavailable."
        elseif q.chatSent then
            self.status = "No channel echo or rogue replies. Roster unavailable."
        else
            self.status = "No replies. Channel roster unavailable. Try Search this zone."
        end
    end
end

function A:PollMember(q)
    local scan = q.roster
    local name,header,_,_,count = GetChannelDisplayInfo(scan.index)
    if hidden(name) or type(name)~="string" or name:lower()~=channel:lower() then
        q.roster = nil
        return
    end
    if hidden(header) or header or hidden(count) or type(count)~="number" then q.roster = nil; return end
    while scan.cursor <= math.min(scan.count,count) do
        local member,_,_,guid = C_ChatInfo.GetChannelRosterInfo(scan.index,scan.cursor)
        scan.cursor = scan.cursor+1
        local key,_,target = identity(member,guid)
        if key and not self.rogues[key] then
            send(q.packet,target)
            return
        end
    end
    q.roster = nil
    if not next(self.rogues) then self.status = "No replies yet. Click Search this zone to try again." end
end

function A:Search(clicked)
    if self.outgoing or self.incoming or self.accepted then return end
    local map = self:CheckZone()
    if busy() or not map or not self.frame:IsShown() then return end
    if not self.connected then
        self.status = "Addon messaging unavailable."
    elseif self:Join() then
        self:ClearSearch()
        local now = GetTime()
        self.sequence = (self.sequence or 0)+1
        local token = tostring(math.floor(now*1000)) .. tostring(self.sequence)
        local boxID = self.box and self.box.id or 0
        local packet = ("Q:%s:%d:%d"):format(token,map,boxID)
        local q = {token=token,packet=packet,box=boxID,untilTime=now+searchWindow}
        self.query = q
        self.status = "Searching for available rogues in this zone..."
        local number = channelID()
        local sent = send(packet,tostring(number),"CHANNEL")
        -- Forever may accept an addon broadcast without delivering it.
        -- Regular channel chat requires the player's original click.
        if clicked then
            local chat = C_ChatInfo.SendChatMessage or SendChatMessage
            local ok,result = pcall(chat,prefix.." "..packet,"CHANNEL",nil,number)
            q.chatSent = ok and result ~= false
            sent = sent or q.chatSent
        end
        q.fallbackAt = sent and now+replyWait or now
    elseif self.joining then
        self.pendingSearch = true
    end
    self:Refresh()
end

function A:ChannelLine(line, sender, _, _, _, _, _, _, base, _, _, guid)
    if hidden(line) or hidden(sender) or hidden(base) or hidden(guid) then return end
    if type(base) ~= "string" or base:lower() ~= channel:lower() or type(sender) ~= "string" then return end
    if type(line) == "string" and line:sub(1,#prefix+1) == prefix.." " then
        local packet = line:sub(#prefix+2)
        if self.query and packet == self.query.packet and guid and guid == UnitGUID("player") then
            self.query.echo = true
            return
        end
        self:AnswerSearch(packet,sender,guid)
    end
end

local function listingPacket(action,token,map,box,rank,modifier,x,y)
    return ("%s:%s:%d:%d:%d:%d:%d:%d"):format(action,token,map,box,rank,modifier,x*10000,y*10000)
end

function A:AnswerSearch(line,sender,guid)
    if not available() or self.incoming or self.accepted or self.outgoing then return end
    if #line > 64 then return end
    local token, map, box = line:match("^Q:(%d+):(%d+):(%d+)$")
    if not token or #token > 20 then return end
    local key, name, target = identity(sender,guid)
    if not key then return end
    local effective,rank,modifier = self:Skill()
    local here,x,y = self:CheckZone()
    if not canOpen(effective, tonumber(box)) or here ~= tonumber(map) or not x then return end
    local now = GetTime()
    self.offers = self.offers or {}
    local previous = self.offers[key]
    if previous and previous.token == token and previous.expires > now then return end
    local reply = listingPacket("A",token,here,box,rank,modifier,x,y)
    if send(reply, target) then
        self.offers[key] = {key=key,name=name,target=target,token=token,box=tonumber(box),
            expires=now+searchWindow,mode="0",sent=now,x=x,y=y,rank=rank,modifier=modifier}
        return
    end
    self.status = "On duty. Could not send the search reply to "..name.."."
    self:Refresh()
end

-- Share changes only during the original search window.
function A:UpdatePositions(now,effective,rank,modifier,x,y)
    for key,offer in pairs(self.offers or {}) do
        if offer.expires <= now then
            self.offers[key] = nil
        elseif not canOpen(effective, offer.box) then
            self:Reply(offer,"X")
            self.offers[key] = nil
        elseif now-offer.sent >= updateInterval and
            (x ~= offer.x or y ~= offer.y or rank ~= offer.rank or modifier ~= offer.modifier) then
            local packet = listingPacket("M",offer.token,self.map,offer.box,rank,modifier,x,y)
            if send(packet,offer.target) then
                offer.sent,offer.x,offer.y = now,x,y
                offer.rank,offer.modifier = rank,modifier
            end
        end
    end
end

function A:RemovePeer(sender, guid)
    local key = identity(sender,guid)
    if not key then return end
    -- Offline notices can use First-Surname instead of the addon's First Surname.
    if not self.rogues[key] then
        for listingKey,rogue in pairs(self.rogues) do
            if rogue.name:gsub("%s+","-") == sender then
                key = listingKey
                break
            end
        end
    end
    self.rogues[key] = nil
    if self.offers then self.offers[key] = nil end
    local request = self.outgoing or self.incoming or self.accepted
    if request and request.key == key then
        self.outgoing,self.incoming,self.accepted = nil,nil,nil
        self.status = request.name.." is unavailable."
    end
    self:Refresh()
end

function A:ChannelNotice(event, sender, _, _, _, _, _, _, base, _, _, guid)
    if hidden(event) or hidden(base) or type(base) ~= "string" or base:lower() ~= channel:lower() then return end
    if event == "LEAVE" then self:RemovePeer(sender,guid) end
    if event == "YOU_LEFT" then
        self:ClearSearch()
        self:StopDuty()
        self.status = "Left McAwesomeLocks. Rejoin to search."
        self:Refresh()
    end
end

function A:SystemLine(line)
    if hidden(line) or type(line) ~= "string" or not ERR_CHAT_PLAYER_NOT_FOUND_S then return end
    local pattern = ERR_CHAT_PLAYER_NOT_FOUND_S:gsub("([^%w])","%%%1"):gsub("%%%%s","(.+)")
    local sender = line:match("^"..pattern.."$")
    if sender then self:RemovePeer(sender) end
end

-- Channel and addon events can give different forms of the same name.
-- Only resolve an alias inside the existing search, never for a new listing.
local function peerKey(peers,key,sender,token,box)
    if not peers then return key end
    local exact = peers[key]
    if exact then
        -- The short key alone cannot distinguish two different surnames.
        local full = displayName(sender)
        if full and full:find(" ",1,true) and exact.name:find(" ",1,true) and full ~= exact.name then return end
        return key
    end
    local short = key:match("^[^-]+")
    local localKey = short.."-"
    local localPeer = peers[localKey]
    if localPeer and localPeer.token == token and localPeer.box == box then
        local full = localPeer.name:gsub("%s+","-")
        if full == sender or localPeer.name:lower() == short then
            return localKey
        end
    end
    return key
end

function A:Receive(tag, message, route, sender, _, _, _, _, _, _, _, guid)
    if issecretvalue and (issecretvalue(tag) or issecretvalue(message) or issecretvalue(route) or issecretvalue(sender)) then return end
    if tag ~= prefix or type(sender) ~= "string" or type(message) ~= "string" or #message > 80 then return end
    if (route=="CHANNEL" or route=="WHISPER") and message:sub(1,2)=="Q:" then
        self:AnswerSearch(message,sender,guid)
        return
    end
    if route ~= "WHISPER" then return end
    local key,name,target = identity(sender,guid)
    if not key then return end
    local action, token, map, box, rest = message:match("^([AMNRXY]):(%d+):(%d+):(%d+):(.+)$")
    if not action or #token > 20 then return end
    if tonumber(map) ~= self:CheckZone() then return end
    if action ~= "N" and action ~= "A" and action ~= "M" and not rest:match("^[%d:]+$") then return end
    box = tonumber(box)
    local now = GetTime()
    local q = self.query
    if action == "R" or (action == "N" and rest == "0") then
        key = peerKey(self.offers,key,sender,token,box)
    elseif action == "M" or (action == "N" and rest ~= "0") then
        key = peerKey(self.rogues,key,sender,token,box)
    elseif action == "X" then
        key = peerKey(self.offers,key,sender,token,box)
        if key then key = peerKey(self.rogues,key,sender,token,box) end
    end
    if not key then return end
    local offer = self.offers and self.offers[key]
    local matchingOffer = offer and offer.token == token and offer.box == box and offer.expires > now
    if action == "N" then
        -- Ask only the matched rogue for a surname when the client supplied a short name.
        if rest == "0" and matchingOffer then
            local full = playerName()
            if full and full:find(" ",1,true) then
                send(("N:%s:%d:%d:%s"):format(token,self.map,box,full),offer.target)
            end
        elseif q and q.untilTime > now and q.token == token and q.box == box then
            local entry = self.rogues[key]
            local first = rest:match("^(%S+) %S+$")
            if entry and first and first == entry.name and not rest:find("[%c|:%-]") then
                entry.name = rest
                self:Refresh()
            end
        end
        return
    elseif action == "X" and matchingOffer and rest == "0" then
        self.offers[key] = nil
        return
    elseif action == "A" or action == "M" then
        if not q or q.untilTime <= now or q.token ~= token or q.box ~= box or (self.box and self.box.id or 0) ~= box then return end
        if not self.frame:IsShown() or self.outgoing or self.incoming or self.accepted then return end
        local existing = self.rogues[key]
        if action == "A" and existing then return end
        if action == "M" and not existing then return end
        local rank, modifier, x, y = rest:match("^(%d+):(%-?%d+):(%d+):(%d+)$")
        if not rank then return end
        rank,modifier,x,y = tonumber(rank),tonumber(modifier),tonumber(x),tonumber(y)
        local effective = self:EffectiveSkill(rank,modifier)
        if not canOpen(effective, box) or rank > 1000 or effective > 1005 or not validPoint(x,y) then return end
        q.fallbackAt = nil
        local entry = existing or {key=key,name=name,target=target,token=token,box=box,mode="0"}
        if name:find(" ",1,true) then entry.name = name end
        entry.rank,entry.effective,entry.x,entry.y = rank,effective,x/10000,y/10000
        self.rogues[key] = entry
        if action == "A" then
            if not name:find(" ",1,true) then self:Reply(entry,"N") end
            self.status = self.box and "Click a name to whisper or request a pick below it." or "Click a name to whisper. Select a lockbox to request a pick."
        end
    elseif action == "R" then
        if not matchingOffer or not self.required[box] then return end
        local mode,x,y = rest:match("^([12]):(%d+):(%d+)$")
        x,y = tonumber(x),tonumber(y)
        if not validPoint(x,y) then return end
        self.offers[key] = nil
        if not name:find(" ",1,true) then name = offer.name end
        local request = {key=key,name=name,target=target,token=token,box=box,mode=mode,
            x=x/10000,y=y/10000,expires=now+30}
        if not available() or self.outgoing or self.incoming or self.accepted or not canOpen(self:Skill(), box) then
            self:Reply(request, "X")
            return
        end
        self:Withdraw()
        self:ClearSearch()
        self.incoming = request
        if not self.suppressed then self.frame:Show() end
        self.status = "New pick request from "..name
    else
        local request = self.outgoing or self.incoming or self.accepted
        if action == "X" and q and q.token == token and q.box == box then
            self.rogues[key] = nil
            if not next(self.rogues) then self.status = self.searchPrompt end
        end
        if not request or request.key ~= key or request.token ~= token or request.box ~= box or request.expires <= now then
            self:Refresh()
            return
        end
        if action == "X" then
            self.rogues[key], self.outgoing, self.incoming, self.accepted = nil,nil,nil,nil
            self.status = name.." ended the request."
        elseif self.outgoing and not request.accepted then
            local mode,x,y = rest:match("^([12]):(%d+):(%d+)$")
            x,y = tonumber(x),tonumber(y)
            if mode ~= request.mode or not validPoint(x,y) then return end
            request.x,request.y = x/10000,y/10000
            request.accepted = true
            request.expires = now+90
            self.status = request.name.." accepted. Meet at the marked location."
        end
    end
    self:Refresh()
end

function A:Reply(request, action)
    local payload = request.mode
    if action ~= "X" and action ~= "N" then
        local map,x,y = self:Location()
        if map ~= self.map then return false end
        payload = ("%s:%d:%d"):format(payload,x*10000,y*10000)
    end
    return send(("%s:%s:%d:%d:%s"):format(action,request.token,self.map,request.box,payload),request.target)
end

function A:Request(rogue, mode)
    if busy() or not self.box or not rogue or rogue.isPlayer or self.outgoing or self.incoming or self.accepted then return end
    self:Scan()
    if not self.box or not self:CheckZone() or not self.query or self.query.untilTime <= GetTime() then return end
    if self.rogues[rogue.key] ~= rogue then return end
    if not canOpen(rogue.effective, self.box.id) then return end
    if mode == "1" and not canInvite() then
        self.status = "Ask your group leader to invite the rogue, or request an invite."
    else
        local request = {key=rogue.key,name=rogue.name,target=rogue.target,x=rogue.x,y=rogue.y,
            mode=mode,token=self.query.token,box=self.box.id,expires=GetTime()+30}
        if self:Reply(request,"R") then
            self:Withdraw()
            self.outgoing = request
            self:ClearSearch()
            self.status = "Requested a pick from "..rogue.name..". Waiting for a reply."
        else
            self.rogues[rogue.key] = nil
            self.status = "Request failed. Search again."
        end
    end
    self:Refresh()
end

function A:Respond(accept)
    local r = self.incoming
    if not r or busy() or not self:CheckZone() or self.incoming ~= r then return end
    if r.expires <= GetTime() or not available() or not canOpen(self:Skill(), r.box) then accept = false end
    if accept and r.mode == "2" and not canInvite() then
        self.status = "Your group leader needs to invite "..r.name.."."
        self:Refresh()
        return
    end
    self.incoming = nil
    if self:Reply(r,accept and "Y" or "X") and accept then
        r.expires = GetTime()+90
        self.accepted = r
        self.status = "Accepted. Meet "..r.name.." and trade the box."
    else
        self.status = accept and "Reply failed." or "Request declined."
    end
    self:Refresh()
end

local function tryComposer(open, ...)
    if type(open) ~= "function" then return false end
    local ok,result = pcall(open,...)
    return ok and result ~= false
end

function A:OpenWhisper(rogue)
    if not rogue or rogue.isPlayer or not self.frame:IsShown() or not self:CheckZone() then return end
    if not self.query or self.query.untilTime <= GetTime() or self.rogues[rogue.key] ~= rogue then return end
    -- Forever chat uses First-Surname. Preserve the original route for a
    -- different realm or when the client only supplied a short name.
    local target = rogue.target
    if rogue.key:sub(-1) == "-" and rogue.name:find(" ",1,true) then target = rogue.name end
    target = target:gsub("%s+","-")
    if target:find("[%c|:]") then return end
    -- Use the game's composer so native chat and chat replacements share
    -- the same click path. Only the player submits the message.
    if tryComposer(ChatFrameUtil and ChatFrameUtil.SendTell,target) then return end
    if tryComposer(ChatFrame_SendTell,target) then return end
    local draft = "/w "..target.." "
    local frame = SELECTED_CHAT_FRAME or DEFAULT_CHAT_FRAME
    if tryComposer(ChatFrameUtil and ChatFrameUtil.OpenChat,draft,frame) then return end
    if tryComposer(ChatFrame_OpenChat,draft,frame) then return end
    self.status = "Open chat and type /w "..target.." to whisper."
    self:Refresh()
end

function A:Invite()
    local r = self.accepted or self.outgoing
    if not r or busy() or r.expires <= GetTime() or not self:CheckZone() then return end
    if not ((self.accepted and r.mode=="2") or (r.accepted and r.mode=="1")) then return end
    local invite = C_PartyInfo and C_PartyInfo.InviteUnit or InviteUnit
    if not canInvite() then self.status = "Ask your group leader to send the invitation."
    else
        local ok,result = pcall(invite,r.target)
        if ok and result ~= false then
            self.status = "Invite requested for "..r.name.."."
        else
            self.status = "Invite unavailable. Use the group menu."
        end
    end
    self:Refresh()
end

function A:Tick()
    local now = GetTime()
    if self.joining and (channelID() or now >= self.joining) then
        self.joining = nil
        local pending = self.pendingSearch
        self.pendingSearch = nil
        if pending and channelID() then self:Search(false)
        else self.status = channelID() and "Channel ready. Go on duty when ready." or "Channel unavailable. Try again." end
    end
    local map,x,y
    if self.duty or self.query or self.incoming or self.accepted or self.outgoing then map,x,y = self:CheckZone() end
    if self.duty then
        local effective,rank,modifier = self:Skill()
        if not available() or not effective or not map then
            self:Withdraw()
        else
            self:UpdatePositions(now,effective,rank,modifier,x,y)
        end
    end
    if self.query and now >= self.query.untilTime then
        self:ClearSearch()
        self.status = self.searchPrompt
    elseif self.query and self.frame:IsShown() and not busy() and channelID() then
        if self.query.fallbackAt and self.query.fallbackAt <= now then
            self:StartWhisperSearch(self.query)
        end
        if self.query.roster and now >= (self.query.nextWhisper or 0) then
            self.query.nextWhisper = now+1
            self:PollMember(self.query)
        end
    end
    for _, key in ipairs({"incoming","outgoing","accepted"}) do
        local r = self[key]
        if r and r.expires <= now then
            self.rogues[r.key] = nil
            self[key] = nil
            self.status = "Request expired."
        end
    end
    if self.frame:IsShown() then self:Refresh() end
end
