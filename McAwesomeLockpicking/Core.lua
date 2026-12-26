local id, A = ...
A.id = id
A.clientLabel = "WoW Forever"
A.defaults = { hideWhileInCombat = false, locked = false, scale = 1, x = 0, y = 0,
    showMinimap = true, minimapAngle = 205 }
A.settings = {}
A.rogues = {}
A.boxes = {}
A.status = "Select a box, then search your zone."

-- Known container IDs, independent of the language of the item link.
A.required = {
    [3746]=25, [7209]=1, [208838]=1, [227937]=175, [241233]=305,
    [4632]=1, [4633]=25, [4634]=70, [4636]=125, [4637]=175,
    [4638]=225, [5758]=225, [5759]=225, [5760]=225,
    [16882]=1, [16883]=70, [16884]=175, [16885]=250,
    [6354]=1, [6355]=70, [13875]=175, [13918]=250, [12033]=275,
}

local function plain(value)
    if not issecretvalue or not issecretvalue(value) then return value end
end

-- Use one skill snapshot. The client aggregates equipment bonuses in modifier.
local function effectiveSkill(rank, modifier)
    rank, modifier = plain(rank), plain(modifier)
    if type(rank) ~= "number" or rank <= 0 then return end
    if type(modifier) ~= "number" then modifier = 0 end
    local total = rank + modifier
    if total > 0 then return total, rank, modifier end
end

function A:Skill()
    if select(2, UnitClass("player")) ~= "ROGUE" then return end
    if C_SkillInfo and C_SkillInfo.GetSkillLineInfoByID then
        local ok, info = pcall(C_SkillInfo.GetSkillLineInfoByID, 633)
        if ok and type(plain(info)) == "table" and type(plain(info.rank)) == "number" then
            return effectiveSkill(info.rank, info.modifier)
        end
    end
    if GetNumSkillLines and GetSkillLineInfo then
        for i = 1, GetNumSkillLines() do
            local name, header, _, rank, _, modifier = GetSkillLineInfo(i)
            if not header and name == "Lockpicking" then return effectiveSkill(rank, modifier) end
        end
    end
end

function A:Location()
    if not C_Map or not C_Map.GetBestMapForUnit or not C_Map.GetPlayerMapPosition then return end
    local map = plain(C_Map.GetBestMapForUnit("player"))
    if type(map) ~= "number" or map <= 0 then return end
    local point = plain(C_Map.GetPlayerMapPosition(map, "player"))
    if not point then return end
    local x, y = point.x, point.y
    if point.GetXY then x, y = point:GetXY() end
    x, y = plain(x), plain(y)
    if type(x) ~= "number" or type(y) ~= "number" or x < 0 or x > 1 or y < 0 or y > 1 or x+y == 0 then return end
    return map, x, y
end

function A:Scan()
    local boxes, byID = {}, {}
    if C_Container then
        for bag = 0, NUM_BAG_SLOTS or 4 do
            for slot = 1, C_Container.GetContainerNumSlots(bag) or 0 do
                local item = C_Container.GetContainerItemInfo(bag, slot)
                item = plain(item)
                local key = item and plain(item.itemID)
                if key and self.required[key] and not (issecretvalue and issecretvalue(item.hasLoot)) and not item.hasLoot then
                    local box = byID[key]
                    if not box then
                        box = { id=key, need=self.required[key], link=item.hyperlink, count=0 }
                        boxes[#boxes+1], byID[key] = box, box
                    end
                    box.count = box.count + (plain(item.stackCount) or 1)
                end
            end
        end
    end
    self.boxes = boxes
    if self.box and not byID[self.box.id] then self:Select(nil) end
    if self.box then self.box = byID[self.box.id] end
    if not self.box and #boxes > 0 then self:Select(boxes[1]) end
    self:Refresh()
end

function A:Select(box)
    self.box = box
    self:ClearSearch()
    if self.outgoing or self.incoming or self.accepted then return end
    self.status = box and "Ready to search this zone." or "No supported lockboxes in your bags."
end

function A:CombatVisibility()
    local hide = self.settings.hideWhileInCombat and (self.combat or InCombatLockdown())
    if hide and not self.suppressed then
        self.suppressed = true
        self.restore = self.frame:IsShown()
        self.frame:Hide()
        if self.minimapButton then self.minimapButton:Hide() end
    elseif not hide and self.suppressed then
        self.suppressed = nil
        if self.restore then self.frame:Show() end
        self.restore = nil
        if self.minimapButton then self.minimapButton:SetShown(self.settings.showMinimap) end
    end
end

function A:Toggle()
    if self.suppressed then self.restore = false
    elseif self.frame:IsShown() then self.frame:Hide()
    else self.frame:Show() end
end

function A:Event(event, ...)
    if event == "ADDON_LOADED" then
        if ... ~= id then return end
        local saved = McAwesomeLockpickingDB
        self.settings = self:Normalize(saved) or self:Normalize(self.defaults)
        McAwesomeLockpickingDB = self.settings
        self:Build()
        self:Layout()
        self:RegisterSettings()
    elseif event == "PLAYER_LOGIN" then
        self:CreateMinimapButton()
        self:RefreshClassColor()
        self:Connect()
        self:Scan()
    elseif event == "PLAYER_ENTERING_WORLD" or event == "ZONE_CHANGED_NEW_AREA" then
        self:RefreshClassColor()
        self:CheckZone()
        self:Scan()
    elseif event == "MAP_EXPLORATION_UPDATED" then
        if not self.fullTerrain then
            self.artMap = nil
            self:Refresh()
        end
    elseif event == "BAG_UPDATE_DELAYED" or event == "GET_ITEM_INFO_RECEIVED" then
        if self.frame:IsShown() then self:Scan() end
    elseif event == "SKILL_LINES_CHANGED" or event == "PLAYER_EQUIPMENT_CHANGED" then
        if self.duty then self:Tick() end
    elseif event == "PLAYER_REGEN_DISABLED" or event == "PLAYER_REGEN_ENABLED" then
        self.combat = event == "PLAYER_REGEN_DISABLED"
        self:CombatVisibility()
        self:Refresh()
    elseif event == "CHAT_MSG_ADDON" then
        self:Receive(...)
    elseif event == "CHAT_MSG_CHANNEL" then
        self:ChannelLine(...)
    elseif event == "CHAT_MSG_CHANNEL_NOTICE" then
        self:ChannelNotice(...)
    elseif event == "CHAT_MSG_SYSTEM" then
        self:SystemLine(...)
    elseif event == "PLAYER_LOGOUT" then
        self:StopDuty()
    else
        self:Refresh()
    end
end

local events = CreateFrame("Frame")
for _, event in ipairs({"ADDON_LOADED","PLAYER_LOGIN","PLAYER_ENTERING_WORLD","ZONE_CHANGED_NEW_AREA",
    "BAG_UPDATE_DELAYED","GET_ITEM_INFO_RECEIVED","MAP_EXPLORATION_UPDATED","SKILL_LINES_CHANGED","PLAYER_EQUIPMENT_CHANGED",
    "PLAYER_REGEN_DISABLED","PLAYER_REGEN_ENABLED",
    "CHAT_MSG_ADDON","CHAT_MSG_CHANNEL","CHAT_MSG_CHANNEL_NOTICE","CHAT_MSG_SYSTEM",
    "PLAYER_LOGOUT","GROUP_ROSTER_UPDATE","CHANNEL_UI_UPDATE"}) do
    events:RegisterEvent(event)
end
events:SetScript("OnEvent", function(_, event, ...) A:Event(event, ...) end)
local elapsed = 0
events:SetScript("OnUpdate", function(_, dt)
    elapsed = elapsed + dt
    if elapsed < 1 or not A.frame then return end
    elapsed = 0
    A:Tick()
end)
SLASH_MCAWESOMELOCKPICKING1 = "/mclock"
SlashCmdList.MCAWESOMELOCKPICKING = function(arg)
    if arg == "options" then McAwesomeConfigurator:OpenToAddon(id) else A:Toggle() end
end
