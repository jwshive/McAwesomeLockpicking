local _, A = ...
local config = McAwesomeConfigurator

function A:Normalize(source)
    if type(source) ~= "table" then return end
    local result = {}
    for key, default in pairs(self.defaults) do
        local value = source[key]
        if value == nil and (key == "showMinimap" or key == "minimapAngle") then value = default end
        if type(value) ~= type(default) then return end
        if type(value) == "number" and (value ~= value or math.abs(value)==math.huge) then return end
        result[key] = value
    end
    result.scale = math.min(1.25,math.max(.75,result.scale))
    result.minimapAngle = result.minimapAngle % 360
    local maxX = math.max(0,(UIParent:GetWidth()/result.scale-744)/2)
    local maxY = math.max(0,(UIParent:GetHeight()/result.scale-410)/2)
    result.x = math.min(maxX,math.max(-maxX,result.x))
    result.y = math.min(maxY,math.max(-maxY,result.y))
    return result
end

local function apply(source)
    local values = A:Normalize(source)
    if not values then return false,"Invalid "..A.displayName.." settings." end
    for key,value in pairs(values) do A.settings[key] = value end
    A:Layout()
    A:CombatVisibility()
    return true,A.displayName.." settings applied."
end

function A:RegisterSettings()
    self.provider = self.provider or {
        id=self.id, label=self.displayName, apiVersion=1, profileVersion=1, order=110,
        settings={{title=self.displayName.." display", controls={
            {type="button", label="Open finder", onClick=function()
                if not A.suppressed and not A.frame:IsShown() then A:Toggle() end
            end},
            {type="checkbox", key="hideWhileInCombat", label="Hide while in combat", default=false, transferable=true},
            {type="checkbox", key="showMinimap", label="Show minimap button", default=true, transferable=true},
            {type="checkbox", key="locked", label="Lock window position", default=false, transferable=true},
            {type="slider", key="scale", label="Window scale", min=.75, max=1.25, step=.05, default=1, transferable=true},
        }}},
        get=function(key) return A.settings[key] end,
        set=function(key,value)
            if A.defaults[key]==nil then return false end
            local copy = A:Normalize(A.settings)
            if type(A.defaults[key])=="boolean" then value = not not value end
            copy[key] = value
            return apply(copy)
        end,
        reset=function() return apply(A.defaults) end,
        exportProfile=function() return A:Normalize(A.settings) end,
        preflightImport=function(snapshot)
            if not A:Normalize(snapshot) then return false,"Invalid "..A.displayName.." settings." end
            return true,"Ready to import."
        end,
        importProfile=apply,
    }
    config:RegisterAddon(self.provider)
    if not self.launcher and Settings and Settings.RegisterCanvasLayoutCategory and Settings.RegisterAddOnCategory then
        local panel = CreateFrame("Frame")
        local title = panel:CreateFontString(nil,"OVERLAY","GameFontNormalLarge")
        title:SetPoint("TOPLEFT",16,-16)
        title:SetText(self.displayName.." Options")
        table.insert(self.headings,title)
        self:RefreshClassColor()
        local open = CreateFrame("Button",nil,panel,"UIPanelButtonTemplate")
        open:SetPoint("TOPLEFT",16,-52)
        open:SetSize(180,26)
        open:SetText("Open Configurator")
        open:SetScript("OnClick",function() config:OpenToAddon(self.id) end)
        Settings.RegisterAddOnCategory(Settings.RegisterCanvasLayoutCategory(panel,self.displayName))
        self.launcher = panel
    end
end
