local _, A = ...
local function label(parent,x,y,width,heading)
    local text = parent:CreateFontString(nil,"OVERLAY",heading and "GameFontNormalLarge" or "GameFontHighlight")
    text:SetPoint("TOPLEFT",x,-y)
    text:SetWidth(width)
    text:SetJustifyH("LEFT")
    text:SetWordWrap(false)
    if heading then A.headings[#A.headings+1] = text end
    return text
end

local function button(parent,x,y,width,title,click)
    local b = CreateFrame("Button",nil,parent,"UIPanelButtonTemplate")
    b:SetSize(width,25)
    b:SetPoint("TOPLEFT",x,-y)
    b:SetText(title)
    b:SetScript("OnClick",click)
    return b
end

function A:RefreshClassColor()
    local class = select(2,UnitClass("player"))
    local function valid(c) return c and type(c.r)=="number" and type(c.g)=="number" and type(c.b)=="number" end
    local c = CUSTOM_CLASS_COLORS and CUSTOM_CLASS_COLORS[class]
    if not valid(c) then c = RAID_CLASS_COLORS and RAID_CLASS_COLORS[class] end
    if not valid(c) then c = {r=.34,g=.72,b=.95} end
    for _, text in ipairs(self.headings) do text:SetTextColor(c.r,c.g,c.b) end
end

local function itemName(id)
    local info = C_Item and C_Item.GetItemInfo or GetItemInfo
    return (info and info(id)) or ("Item "..id)
end

local function marker(parent)
    local pin = CreateFrame("Frame",nil,parent)
    pin:SetSize(14,14)
    pin:EnableMouse(true)
    local function circle(size,layer,r,g,b)
        local texture = pin:CreateTexture(nil,"OVERLAY",nil,layer)
        texture:SetSize(size,size)
        texture:SetPoint("CENTER")
        texture:SetColorTexture(r,g,b,1)
        local mask = pin:CreateMaskTexture()
        mask:SetTexture("Interface\\CharacterFrame\\TempPortraitAlphaMask","CLAMPTOBLACKADDITIVE","CLAMPTOBLACKADDITIVE")
        mask:SetAllPoints(texture)
        texture:AddMaskTexture(mask)
        return texture
    end
    pin.halo = circle(20,1,1,1,1)
    pin.halo:Hide()
    circle(14,2,.09,.055,.012)
    circle(10,3,1,.79,.13)
    pin:SetScript("OnEnter",function()
        pin.halo:Show()
        GameTooltip:SetOwner(pin,"ANCHOR_RIGHT")
        GameTooltip:SetText(pin.nameText)
        local location = ("%.1f, %.1f"):format(pin.x*100,pin.y*100)
        if type(pin.distance) == "number" then location = location..("   ~%.0f yd"):format(pin.distance) end
        GameTooltip:AddLine(location,1,1,1)
        GameTooltip:Show()
    end)
    pin:SetScript("OnLeave",function()
        pin.halo:Hide()
        GameTooltip:Hide()
    end)
    pin:SetScript("OnHide",function() pin.halo:Hide() end)
    return pin
end

-- Map tiles use a full tile at the edges. Overlay files are padded only
-- to the next power of two, so their transparent padding needs a different crop.
local function paddedSize(size)
    local padded = 16
    while padded < size do padded = padded*2 end
    return padded
end

function A:DrawOverlays(map,layer,scale)
    local artID = C_Map.GetMapArtID and C_Map.GetMapArtID(map)
    local pieces = self.mapOverlays[artID]
    self.fullTerrain = pieces ~= nil
    if not pieces then
        pieces = {}
        local getExplored = C_MapExplorationInfo and C_MapExplorationInfo.GetExploredMapTextures
        local ok, explored = pcall(getExplored,map)
        if ok and explored then
            for _,info in ipairs(explored) do
                if not info.isShownByMouseOver and info.fileDataIDs then
                    pieces[#pieces+1] = {info.offsetX,info.offsetY,info.textureWidth,info.textureHeight,unpack(info.fileDataIDs)}
                end
            end
        end
    end
    local tw,th = layer.tileWidth,layer.tileHeight
    local count = 0
    for _,piece in ipairs(pieces) do
        local left,top,width,height = unpack(piece,1,4)
        local cols = math.ceil(width/tw)
        for i=5,#piece do
            local dx,dy = (i-5)%cols*tw,math.floor((i-5)/cols)*th
            local x,y = left+dx,top+dy
            local pw,ph = math.min(tw,width-dx),math.min(th,height-dy)
            local visibleW,visibleH = math.min(pw,layer.layerWidth-x),math.min(ph,layer.layerHeight-y)
            if visibleW>0 and visibleH>0 then
                count = count+1
                local tile = self.overlays[count] or self.canvas:CreateTexture(nil,"ARTWORK",nil,1)
                self.overlays[count] = tile
                tile:ClearAllPoints()
                tile:SetPoint("TOPLEFT",x*scale,-y*scale)
                tile:SetSize(visibleW*scale,visibleH*scale)
                tile:SetTexture(piece[i])
                tile:SetTexCoord(0,visibleW/paddedSize(pw),0,visibleH/paddedSize(ph))
                tile:Show()
            end
        end
    end
end

function A:DrawMap(map)
    if self.artMap == map then return end
    self.artMap = nil
    self.fullTerrain = nil
    for _, tile in ipairs(self.tiles) do tile:Hide() end
    for _, tile in ipairs(self.overlays) do tile:Hide() end
    local canvas = self.canvas
    canvas:SetSize(320,214)
    self.grid:SetShown(map ~= nil)
    if not map or not C_Map.GetMapArtLayers or not C_Map.GetMapArtLayerTextures then return end
    local ok,layers = pcall(C_Map.GetMapArtLayers,map)
    local layer = ok and layers and layers[1]
    if not layer then return end
    local w,h,tw,th = layer.layerWidth,layer.layerHeight,layer.tileWidth,layer.tileHeight
    if not w or not h or not tw or not th or math.min(w,h,tw,th)<=0 then return end
    local read,files = pcall(C_Map.GetMapArtLayerTextures,map,1)
    if not read or not files or #files==0 then return end
    self.artMap = map
    self.grid:Hide()
    local scale = math.min(320/w,214/h)
    canvas:SetSize(w*scale,h*scale)
    local cols = math.ceil(w/tw)
    for i, file in ipairs(files) do
        local x,y = (i-1)%cols*tw,math.floor((i-1)/cols)*th
        local width,height = math.min(tw,w-x),math.min(th,h-y)
        if height > 0 then
            local tile = self.tiles[i] or canvas:CreateTexture(nil,"ARTWORK")
            self.tiles[i] = tile
            tile:ClearAllPoints()
            tile:SetPoint("TOPLEFT",x*scale,-y*scale)
            tile:SetSize(width*scale,height*scale)
            tile:SetTexture(file)
            tile:SetTexCoord(0,width/tw,0,height/th)
            tile:Show()
        end
    end
    self:DrawOverlays(map,layer,scale)
end

local function place(pin,canvas,x,y,name,distance)
    pin.nameText = name
    pin.distance = distance
    pin.x,pin.y = x,y
    pin:ClearAllPoints()
    pin:SetPoint("CENTER",canvas,"TOPLEFT",x*canvas:GetWidth(),-y*canvas:GetHeight())
    pin:Show()
end

function A:PositionMinimapButton()
    local button = self.minimapButton
    if not button or button:GetParent() ~= Minimap then return end
    local angle = math.rad(self.settings.minimapAngle)
    local x,y = math.cos(angle),math.sin(angle)
    if GetMinimapShape and GetMinimapShape() == "SQUARE" then
        local edge = math.max(math.abs(x),math.abs(y))
        x,y = x/edge,y/edge
    end
    button:ClearAllPoints()
    button:SetPoint("CENTER",Minimap,"CENTER",x*Minimap:GetWidth()/2,y*Minimap:GetHeight()/2)
end

function A:CreateMinimapButton()
    if self.minimapButton or not Minimap then return end
    local button = CreateFrame("Button","LibDBIcon10_McAwesomeLockpicking",Minimap)
    self.minimapButton = button
    button:SetSize(31,31)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(Minimap:GetFrameLevel()+8)
    button:RegisterForClicks("LeftButtonUp","RightButtonUp")
    button:RegisterForDrag("LeftButton")
    local icon = button:CreateTexture(nil,"BACKGROUND")
    icon:SetTexture("Interface\\AddOns\\McAwesomeLockpicking\\Media\\Icon.tga")
    icon:SetPoint("TOPLEFT",3,-3)
    icon:SetPoint("BOTTOMRIGHT",-3,3)
    button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight","ADD")
    button:SetScript("OnClick",function(_,mouseButton)
        if mouseButton == "RightButton" then McAwesomeConfigurator:OpenToAddon(self.id)
        else self:Toggle() end
    end)
    button:SetScript("OnEnter",function(owner)
        GameTooltip:SetOwner(owner,"ANCHOR_LEFT")
        GameTooltip:SetText("McAwesome Lockpicking")
        GameTooltip:AddLine("Left-click to toggle the finder. Right-click for settings.",1,1,1)
        GameTooltip:AddLine("Drag to move around the minimap.",1,1,1)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave",function() GameTooltip:Hide() end)
    local function stopDrag()
        if not button.dragging then return end
        button.dragging = nil
        button:SetScript("OnUpdate",nil)
        McAwesomeConfigurator:NotifySettingsChanged(self.id)
    end
    button:SetScript("OnDragStart",function()
        if button:GetParent() ~= Minimap then return end
        button.dragging = true
        GameTooltip:Hide()
        button:SetScript("OnUpdate",function()
            local x,y = GetCursorPosition()
            local cx,cy = Minimap:GetCenter()
            if not cx or not cy then return end
            local scale = Minimap:GetEffectiveScale()
            self.settings.minimapAngle = math.deg(math.atan2(y/scale-cy,x/scale-cx)) % 360
            self:PositionMinimapButton()
        end)
    end)
    button:SetScript("OnDragStop",stopDrag)
    button:SetScript("OnHide",stopDrag)
    button:SetScript("OnShow",function() self:PositionMinimapButton() end)
    self:PositionMinimapButton()
    button:SetShown(self.settings.showMinimap and not self.suppressed)
end

function A:Layout()
    local f,s = self.frame,self.settings
    f:SetScale(s.scale)
    f:ClearAllPoints()
    f:SetPoint("CENTER",UIParent,"CENTER",s.x,s.y)
    if self.minimapButton then
        self:PositionMinimapButton()
        self.minimapButton:SetShown(s.showMinimap and not self.suppressed)
    end
end

function A:Build()
    self.headings,self.tiles,self.overlays,self.rows = {},{},{},{}
    local f = CreateFrame("Frame","McAwesomeLockpickingWindow",UIParent,"BackdropTemplate")
    self.frame = f
    f:Hide()
    f:SetSize(744,410)
    f:SetPoint("CENTER")
    f:SetClampedToScreen(true)
    f:SetMovable(true)
    f:EnableMouse(true)
    f:RegisterForDrag("LeftButton")
    f:SetScript("OnDragStart",function()
        if not self.settings.locked then f:StartMoving() end
    end)
    f:SetScript("OnDragStop",function()
        f:StopMovingOrSizing()
        local x,y = f:GetCenter()
        local cx,cy = UIParent:GetCenter()
        self.settings.x,self.settings.y = x-cx/self.settings.scale,y-cy/self.settings.scale
        McAwesomeConfigurator:NotifySettingsChanged(self.id)
    end)
    f:SetBackdrop({bgFile="Interface\\Buttons\\WHITE8X8",edgeFile="Interface\\Buttons\\WHITE8X8",edgeSize=1})
    f:SetBackdropColor(.025,.035,.052,.98)
    f:SetBackdropBorderColor(.18,.31,.43,1)
    local header = f:CreateTexture(nil,"BACKGROUND",nil,1)
    header:SetPoint("TOPLEFT",1,-1)
    header:SetPoint("TOPRIGHT",-1,-1)
    header:SetHeight(35)
    header:SetColorTexture(.045,.10,.15,1)
    label(f,14,9,420,true):SetText("McAwesome Lockpicking")
    local close = CreateFrame("Button",nil,f,"UIPanelCloseButton")
    close:SetPoint("TOPRIGHT",-3,-2)
    table.insert(UISpecialFrames,f:GetName())
    button(f,620,5,82,"Settings",function() McAwesomeConfigurator:OpenToAddon(self.id) end)
    self.dutyButton = button(f,448,5,166,"Go on duty",function() self:ToggleDuty() end)
    self.dutyButton:SetScript("OnEnter",function(b)
        GameTooltip:SetOwner(b,"ANCHOR_BOTTOM")
        GameTooltip:SetText("Share your skill and location with matching searches until you go off duty or reload.")
        GameTooltip:Show()
    end)
    self.dutyButton:SetScript("OnLeave",function() GameTooltip:Hide() end)
    local function cycle(step)
        if #self.boxes == 0 then return end
        local selected = 0
        for i, box in ipairs(self.boxes) do
            if box == self.box then selected = i; break end
        end
        local index = (selected+step)%(#self.boxes+1)
        self:Select(self.boxes[index])
        self:Refresh()
    end
    self.previousBox = button(f,12,45,28,"<",function() cycle(-1) end)
    self.nextBox = button(f,44,45,28,">",function() cycle(1) end)
    self.boxLabel = label(f,84,51,470)
    self.search = button(f,562,45,170,"Search this zone",function()
        self:Scan()
        self:Search(true)
    end)
    self.zone = label(f,14,84,320,true)
    self.title = label(f,350,84,370,true)
    self.canvas = CreateFrame("Frame",nil,f)
    self.canvas:SetPoint("CENTER",f,"TOPLEFT",174,-213)
    self.canvas:SetSize(320,214)
    local background = self.canvas:CreateTexture(nil,"BACKGROUND")
    background:SetAllPoints()
    background:SetColorTexture(.015,.022,.035,1)
    self.grid = CreateFrame("Frame",nil,self.canvas)
    self.grid:SetAllPoints()
    self.grid:Hide()
    for i=1,9 do
        local vertical = self.grid:CreateTexture(nil,"ARTWORK")
        vertical:SetColorTexture(.18,.31,.43,.65)
        vertical:SetSize(1,214)
        vertical:SetPoint("TOPLEFT",i*32,0)
        local horizontal = self.grid:CreateTexture(nil,"ARTWORK")
        horizontal:SetColorTexture(.18,.31,.43,.65)
        horizontal:SetSize(320,1)
        horizontal:SetPoint("TOPLEFT",0,-i*21.4)
    end
    self.playerPin = marker(self.canvas)
    self.legend = label(f,14,330,320)
    self.meetingPin = marker(self.canvas)
    local nameX, skillX, effectiveX, right = 350, 516, 606, 732
    self.rogueHeader = label(f,nameX,106,skillX-nameX-12,true)
    self.rogueHeader:SetText("Rogue")
    self.skillHeader = label(f,skillX,106,effectiveX-skillX-12,true)
    self.skillHeader:SetText("Skill Level")
    self.effectiveHeader = label(f,effectiveX,106,right-effectiveX,true)
    self.effectiveHeader:SetText("Effective Skill Level")
    self.rogueHeader:SetFontObject(GameFontNormal)
    self.skillHeader:SetFontObject(GameFontNormal)
    self.effectiveHeader:SetFontObject(GameFontNormal)
    self.columnDivider = f:CreateTexture(nil,"ARTWORK")
    self.columnDivider:SetColorTexture(.18,.31,.43,1)
    self.columnDivider:SetPoint("TOPLEFT",skillX-12,-106)
    self.columnDivider:SetSize(1,17)
    self.effectiveDivider = f:CreateTexture(nil,"ARTWORK")
    self.effectiveDivider:SetColorTexture(.18,.31,.43,1)
    self.effectiveDivider:SetPoint("TOPLEFT",effectiveX-12,-106)
    self.effectiveDivider:SetSize(1,17)
    for i=1,5 do
        local y = 128+(i-1)*42
        local row = {label=label(f,nameX,y,skillX-nameX-12),pin=marker(self.canvas)}
        row.skill = label(f,skillX,y,effectiveX-skillX-12)
        row.effective = label(f,effectiveX,y,right-effectiveX)
        row.effective:SetTextColor(.38,.85,.48)
        local nameArea = CreateFrame("Button",nil,f)
        nameArea:SetPoint("TOPLEFT",nameX,-y)
        nameArea:SetSize(skillX-nameX-12,15)
        nameArea:EnableMouse(true)
        nameArea:SetScript("OnClick",function() self:OpenWhisper(row.rogue) end)
        nameArea:SetScript("OnEnter",function(b)
            if row.rogue then
                local pin = row.rogue.isPlayer and self.playerPin or row.pin
                pin.halo:Show()
                if not row.rogue.isPlayer then
                    GameTooltip:SetOwner(b,"ANCHOR_RIGHT")
                    GameTooltip:SetText("Click to whisper "..row.rogue.name)
                    GameTooltip:Show()
                end
            end
        end)
        nameArea:SetScript("OnLeave",function()
            GameTooltip:Hide()
            row.pin.halo:Hide()
            self.playerPin.halo:Hide()
        end)
        row.nameArea = nameArea
        row.mine = button(f,350,y+15,184,"Request + invite rogue",function() self:Request(row.rogue,"1") end)
        row.theirs = button(f,540,y+15,192,"Request + ask for invite",function() self:Request(row.rogue,"2") end)
        for _,control in ipairs({row.mine,row.theirs}) do
            control:HookScript("OnEnter",function() row.pin.halo:Show() end)
            control:HookScript("OnLeave",function() row.pin.halo:Hide() end)
        end
        self.rows[i] = row
    end
    self.prev = button(f,350,340,70,"Back",function() self.page=self.page-1; self:Refresh() end)
    self.next = button(f,426,340,70,"Next",function() self.page=self.page+1; self:Refresh() end)
    self.accept = button(f,350,340,92,"Accept",function() self:Respond(true) end)
    self.decline = button(f,448,340,92,"Decline",function() self:Respond(false) end)
    self.invite = button(f,350,340,155,"Send invite",function() self:Invite() end)
    self.done = button(f,548,340,184,"Clear request",function() self:Cancel() end)
    self.notice = label(f,14,373,716)
    self.notice:SetWordWrap(true)
    self.notice:SetHeight(32)
    self:RefreshClassColor()
    f:SetScript("OnShow",function()
        self:CheckZone()
        self:Scan()
    end)
    f:SetScript("OnHide",function()
        if (self.query or self.pendingSearch) and not self.suppressed then
            self:ClearSearch()
            if not self.outgoing then self.status = self.searchPrompt end
        end
    end)
end

function A:Refresh()
    if not self.frame or not self.frame:IsShown() then return end
    local map,x,y = self:Location()
    local info = map and C_Map.GetMapInfo and C_Map.GetMapInfo(map)
    self.zone:SetText(info and info.name or "Location unavailable")
    self:DrawMap(map)
    local box = self.box
    self.boxLabel:SetText(box and ("%s x%d   |cffffd45bSkill %d|r"):format(itemName(box.id),box.count,box.need)
        or (#self.boxes>0 and "All rogues" or "All rogues  |  No supported boxes in your bags"))
    local rogue = select(2,UnitClass("player"))=="ROGUE"
    self.dutyButton:SetShown(rogue)
    self.dutyButton:SetText(self.duty and "Go off duty" or "Go on duty")
    local r = self.incoming or self.accepted or self.outgoing
    local ready = not self.combat and not InCombatLockdown()
    self.accept:SetEnabled(ready)
    self.decline:SetEnabled(ready)
    self.invite:SetEnabled(ready)
    self.previousBox:SetEnabled(#self.boxes>0)
    self.nextBox:SetEnabled(#self.boxes>0)
    self.search:SetEnabled(ready and map~=nil and not r)
    local list = {}
    local w,h
    if map and C_Map.GetMapWorldSize then w,h = C_Map.GetMapWorldSize(map) end
    for _, entry in pairs(self.rogues) do
        if map and map == self.map then
            local dx,dy = (entry.x-x)*(w or 1),(entry.y-y)*(h or 1)
            entry.distance = math.sqrt(dx*dx+dy*dy)
            list[#list+1] = entry
        end
    end
    table.sort(list,function(a,b) return a.distance==b.distance and a.name<b.name or a.distance<b.distance end)
    local player = self:LocalRogue(map,x,y)
    if player then
        table.insert(list,1,player)
        place(self.playerPin,self.canvas,x,y,"You")
    else self.playerPin:Hide() end
    local pages = math.max(1,math.ceil(#list/5))
    self.page = math.min(pages,math.max(1,self.page or 1))
    self.title:SetText(("Available Rogues  (%d)"):format(#list))
    self.rogueHeader:SetShown(not r)
    self.skillHeader:SetShown(not r)
    self.effectiveHeader:SetShown(not r)
    self.columnDivider:SetShown(not r)
    self.effectiveDivider:SetShown(not r)
    self.prev:SetShown(not r and self.page>1)
    self.next:SetShown(not r and self.page<pages)
    self.accept:SetShown(self.incoming~=nil)
    self.decline:SetShown(self.incoming~=nil)
    self.invite:SetShown((self.accepted and r.mode=="2") or (self.outgoing and r.accepted and r.mode=="1") or false)
    self.done:SetShown(self.accepted~=nil or self.outgoing~=nil)
    for i,row in ipairs(self.rows) do
        local entry = not r and list[(self.page-1)*5+i]
        row.rogue = entry
        row.nameArea:SetShown(entry~=nil)
        row.label:SetText("")
        row.label:SetTextColor(1,1,1)
        row.skill:SetText(entry and tostring(entry.rank) or "")
        row.effective:SetText(entry and tostring(entry.effective) or "")
        local remote = entry and not entry.isPlayer
        if not remote then row.pin:Hide() end
        row.mine:SetEnabled(ready)
        row.theirs:SetEnabled(ready)
        row.mine:SetShown(remote and box~=nil or false)
        row.theirs:SetShown(remote and box~=nil or false)
        if entry and entry.isPlayer then
            row.label:SetText("|cffffca21You|r   "..entry.name)
        elseif entry then
            row.label:SetTextColor(.34,.72,.95)
            row.label:SetText(entry.name)
            place(row.pin,self.canvas,entry.x,entry.y,entry.name,w and h and entry.distance)
        end
    end
    if not r or not map or map ~= self.map then self.meetingPin:Hide() end
    self.legend:SetText(map and (r or #list>0) and "Hover over a dot for location details." or "")
    if r then
        self.title:SetText(self.incoming and "Incoming request" or (self.outgoing and not r.accepted and "Waiting for reply" or "Meeting up"))
        if map and map == self.map then place(self.meetingPin,self.canvas,r.x,r.y,r.name) end
        self.rows[1].label:SetText(r.name.."   "..itemName(r.box))
        self.rows[2].label:SetText(r.mode=="1" and "Customer invites rogue" or "Rogue invites customer")
        self.rows[3].label:SetText(("Last reported position   %.1f, %.1f"):format(r.x*100,r.y*100))
    end
    self.notice:SetText(self.status)
end
