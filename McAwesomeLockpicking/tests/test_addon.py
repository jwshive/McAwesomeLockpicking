from pathlib import Path

import pytest
from lupa.lua51 import LuaRuntime


ROOT = Path(__file__).resolve().parents[1]
NAME = ROOT.name
TOC = (ROOT / f"{NAME}.toc").read_text(encoding="utf8")
FILES = [line for line in TOC.splitlines() if line.endswith(".lua")]

MOCK = """
now, zone, rank, channel = 100, 42, 175, 3
bag = {{itemID=4637}, {itemID=4637}, {itemID=4638}, {itemID=4632,hasLoot=true}}
SlashCmdList, UISpecialFrames = {}, {}
function UnitClass() return class,class end
function UnitName() return player,surname end
function GetUnitName() return fullName or player end
function GetPlayerInfoByGUID(guid) return nil,nil,nil,nil,nil,guidName,guidRealm end
function UnitGUID() return player end
function GetRealmName() return "Test Realm" end
function GetChannelName() return channel end
function JoinTemporaryChannel() joining=true end
function GetTime() return now end
function InCombatLockdown() return combat end
function UnitIsAFK() return afk end
function UnitIsDeadOrGhost() return dead end
function IsInGroup() return grouped end
function UnitIsGroupLeader() return leader end
function UnitIsGroupAssistant() return false end
function InviteUnit(name) invited=name end
ChatFrameUtil={SendTell=function(name) whisperTarget=name end}
ERR_CHAT_PLAYER_NOT_FOUND_S = "No player named '%s' is currently playing."
function GetInventoryItemID(unit,slot) if slot==10 then return gloves end end
function GetNumSkillLines() return 1 end
function GetSkillLineInfo(index) return "Lockpicking",false,false,rank,tempPoints,modifier,300 end
C_SkillInfo = {GetSkillLineInfoByID=function(id)
    assert(id==633)
    return {rank=rank,modifier=modifier,tempPoints=tempPoints}
end}
C_Container = {
    GetContainerNumSlots=function(b) return b==0 and #bag or 0 end,
    GetContainerItemInfo=function(b,s) return bag[s] end
}
C_Map = {
    GetMapArtID=function() return artID end,
    GetBestMapForUnit=function() return zone end,
    GetPlayerMapPosition=function() return {x=pos,y=.25} end,
    GetMapArtLayers=function() return {{layerWidth=mapWidth or 500,layerHeight=mapHeight or 300,tileWidth=256,tileHeight=256}} end,
    GetMapArtLayerTextures=function() return mapWidth and {1,2,3,4,5,6,7,8,9,10,11,12} or {1,2,3,4} end,
    GetMapWorldSize=function() return 1000,600 end
}
C_MapExplorationInfo = {GetExploredMapTextures=function()
    if not explored then return {} end
    return {{offsetX=10,offsetY=20,textureWidth=100,textureHeight=68,fileDataIDs={999}}}
end}
function GetNumDisplayChannels() return 2 end
function GetChannelDisplayInfo(i)
    if i==1 then return "General",false,nil,nil,1 end
    return "McAwesomeLocks",false,nil,nil,rosterSize or 0
end
C_ChatInfo = {
    GetChannelRosterInfo=function(i,j)
        assert(i==2)
        if j==1 then return player,nil,nil,player end
        return "Rill Swift",nil,nil,"Rill Swift"
    end,
    RegisterAddonMessagePrefix=function(tag) return tag=="McLock1" end,
    SendChatMessage=function(line,route,lang,id) assert(route=="CHANNEL" and id==channel); search=line end,
    SendAddonMessage=function(tag,msg,route,target)
        assert(tag=="McLock1")
        if route=="CHANNEL" then
            if not broadcasts then return 7 end
            assert(tonumber(target)==channel)
            broadcast=msg
            polls=(polls or 0)+1
            if noResult then return nil end
            return 0
        end
        assert(route=="WHISPER")
        packet,recipient=msg,target
        return 0
    end
}
local methods = {}
function methods:SetScript(event,fn) self[event]=fn end
function methods:HookScript(event,fn) self[event]=fn end
function methods:AddMaskTexture(mask) self.mask=mask end
function methods:SetColorTexture(r,g,b) self.color={r,g,b} end
function methods:RegisterEvent(event) self[event]=true end
function methods:SetSize(w,h) self.width,self.height=w,h end
function methods:SetWidth(w) self.width=w end
function methods:SetTexture(id) self.file=id end
function methods:SetTexCoord(...) self.uv={...} end
function methods:GetWidth() return self.width end
function methods:GetHeight() return self.height end
function methods:GetFrameLevel() return 1 end
function methods:GetParent() return self.parent end
function methods:GetEffectiveScale() return 2 end
function methods:GetCenter() return 100,100 end
function GetCursorPosition() return 200,400 end
function methods:SetPoint(...) self.anchor={...} end
function methods:SetText(text) self.text=text end
function methods:AddLine(text) self.line=text end
function methods:SetTextColor(r,g,b) self.red=r end
function methods:SetShown(value) self.visible=value end
function methods:SetEnabled(value) self.enabled=value end
function methods:IsShown() return self.visible end
function methods:Hide() self.visible=false; if self.OnHide then self:OnHide() end end
function methods:Show() self.visible=true; if self.OnShow then self:OnShow() end end
function methods:GetName() return self.name end
function CreateFrame(kind,name,parent)
    return setmetatable({name=name,parent=parent},{__index=function(t,k) return methods[k] or function() end end})
end
methods.CreateFontString,methods.CreateTexture,methods.CreateMaskTexture=CreateFrame,CreateFrame,CreateFrame
UIParent=CreateFrame()
UIParent:SetSize(1400,900)
Minimap=CreateFrame()
Minimap:SetSize(160,160)
GameTooltip=CreateFrame()
Settings={RegisterCanvasLayoutCategory=function(panel) return panel end,RegisterAddOnCategory=function() end}
McAwesomeConfigurator={
    NotifySettingsChanged=function(self,id) changed=id end,
    RegisterAddon=function(self,p) assert(not provider or provider==p); provider=p end,
    OpenToAddon=function(self,id) opened=id end
}
CUSTOM_CLASS_COLORS, RAID_CLASS_COLORS = {}, {}
"""


def client(rogue=False, *, broadcasts=False, channel=3, opened=True):
    lua = LuaRuntime()
    lua.execute(MOCK)
    g = lua.globals()
    g.broadcasts, g.channel = broadcasts,channel
    g.player = "Rill Swift" if rogue else "Ada"
    g.pos = .7 if rogue else .2
    g.A = lua.table()
    for name in FILES:
        lua.execute((ROOT / name).read_text(encoding="utf8"), NAME, g.A)
    lua.execute(f'A:Event("ADDON_LOADED","{NAME}")')
    g["class"] = "ROGUE" if rogue else "MAGE"
    lua.execute('A:Event("PLAYER_LOGIN")')
    if opened:
        g.SlashCmdList.MCAWESOMELOCKPICKING("")
    return g


def deliver(source, dest):
    dest.A.Event(dest.A, "CHAT_MSG_ADDON", "McLock1", source.packet, "WHISPER", source.player)


def search(customer, rogue):
    if not customer.A.box:
        customer.A.nextBox.OnClick()
    customer.A.search.OnClick()
    rogue.A.ChannelLine(rogue.A, customer.search, "Ada-TestRealm", *([None]*6), "McAwesomeLocks")


def pair():
    customer, rogue = client(), client(True)
    rogue.A.dutyButton.OnClick()
    search(customer, rogue)
    assert rogue.recipient == "Ada-TestRealm"
    deliver(rogue, customer)
    return customer, rogue


def test_manifest_and_inventory():
    assert "## Interface: 16001" in TOC and "## RequiredDeps: McAwesomeConfigurator" in TOC
    assert "McAwesomeChats" not in TOC
    assert FILES == ["Core.lua", "Finder.lua", "MapOverlays.lua", "UI.lua", "Configurator.lua"]
    g = client()
    assert len(g.A.boxes) == 2 and g.A.boxes[1].count == 2
    assert not g.A.box and g.A.boxLabel.text == "All rogues"
    assert len(list(g.A.required)) == 19
    assert len(g.A.tiles) == 4 and g.A.frame.visible
    assert not g.A.dutyButton.visible


@pytest.mark.parametrize("item_id", [3746, 241233, 208838, 227937])
def test_excluded_containers_do_not_appear_or_trigger_replies(item_id):
    g = client(True)
    g.rank = 305
    g.bag[1].itemID = item_id
    g.bag[2].itemID = item_id
    g.bag[3].itemID = item_id
    g.A.Scan(g.A)
    assert not g.A.box and not len(g.A.boxes) and g.A.search.enabled
    assert not g.A.nextBox.enabled and not g.A.previousBox.enabled
    g.A.dutyButton.OnClick()
    g.A.ChannelLine(g.A, f"McLock1 Q:123:42:{item_id}", "Ada-TestRealm", *([None]*6), "McAwesomeLocks")
    assert not g.packet


def test_player_obtainable_containers():
    g = client()
    expected = {
        4632:1, 4633:25, 4634:70, 4636:125, 4637:175, 4638:225, 5758:225, 5759:225, 5760:225,
        16882:1, 16883:70, 16884:175, 16885:250,
        6354:1, 6355:70, 13875:175, 13918:250,
        7209:1, 12033:275,
    }
    assert dict(g.A.required.items()) == expected
    for i,item_id in enumerate(expected,1):
        g.bag[i] = g.CreateFrame()
        g.bag[i].itemID = item_id
        g.bag[i].hasLoot = False
        g.bag[i].stackCount = 1
    g.A.Scan(g.A)
    assert {box.id:box.need for _,box in g.A.boxes.items()} == expected


@pytest.mark.parametrize("base,bonus,gloves,total", [
    (270, 5, 4248, 280), (270, 4, 273824, 279), (270, 0, None, 275),
    (275, 0, 4248, 280), (275, None, 4248, 280), (300, 5, 4248, 310),
    (270, -5, None, 270),
])
def test_effective_skill_once(base,bonus,gloves,total):
    g = client(True)
    g.rank, g.modifier, g.gloves = base, bonus, gloves
    g.tempPoints = bonus
    assert g.A.Skill(g.A)[0] == total


def test_skill_sources_are_alternatives():
    g = client(True)
    g.rank, g.modifier = 270, 5
    assert g.A.Skill(g.A)[0] == 280
    g.C_SkillInfo = None
    assert g.A.Skill(g.A) == (280,270,5)
    g.modifier = 0
    assert g.A.Skill(g.A) == (275,270,0)


@pytest.mark.parametrize("rank,modifier,eligible", [
    (269, 0, False), (270, 0, True), (265, 5, True), (264, 5, False), (270, -1, False),
])
def test_five_point_allowance_for_275_lock(rank, modifier, eligible):
    c, r = client(), client(True)
    c.bag[1].itemID = r.bag[1].itemID = 12033
    c.A.Scan(c.A)
    r.A.Scan(r.A)
    r.rank, r.modifier = rank, modifier
    r.A.dutyButton.OnClick()
    r.A.nextBox.OnClick()
    search(c, r)
    assert bool(r.A.rows[1].rogue) == eligible
    assert bool(r.packet) == eligible
    assert c.A.box.need == 275
    if not eligible:
        return
    deliver(r, c)
    row = c.A.rows[1]
    assert row.rogue.rank == rank and row.skill.text == str(rank)
    assert row.effective.text == "275"
    assert r.A.rows[1].skill.text == str(rank) and r.A.rows[1].effective.text == "275"
    assert row.mine.visible and row.theirs.visible
    row.mine.OnClick()
    deliver(c, r)
    assert r.A.incoming.box == 12033
    r.A.accept.OnClick()
    deliver(r, c)
    assert c.A.outgoing.accepted


def test_gloves_change_availability_and_search_reply():
    c,r = client(),client(True)
    c.bag[1].itemID = 12033
    c.A.Scan(c.A)
    r.rank = 269
    r.A.dutyButton.OnClick()
    search(c,r)
    assert not r.packet
    r.gloves, r.modifier = 4248, 5
    r.A.Event(r.A,"PLAYER_EQUIPMENT_CHANGED",10)
    assert r.A.rows[1].skill.text == "269" and r.A.rows[1].effective.text == "279"
    search(c,r)
    deliver(r,c)
    assert c.A.rows[1].skill.text == "269" and c.A.rows[1].effective.text == "279"
    r.gloves, r.modifier = None, 0
    r.A.Event(r.A,"SKILL_LINES_CHANGED")
    assert r.packet.startswith("X:")
    deliver(r,c)
    assert not c.A.rows[1].rogue and not c.A.rows[1].pin.visible


def test_skill_columns_update_when_gear_changes_without_moving():
    c, r = pair()
    r.rank = 270
    for elapsed, modifier, expected in [(3, 0, 275), (6, 5, 280), (9, -1, 274), (12, 0, 275)]:
        r.now = c.now = 100 + elapsed
        r.modifier = modifier
        r.A.Event(r.A, "PLAYER_EQUIPMENT_CHANGED", 10)
        assert r.packet.startswith("M:")
        deliver(r, c)
        for player in (c, r):
            row = player.A.rows[1]
            assert row.skill.text == "270" and row.effective.text == str(expected)


def test_gear_removed_before_acceptance():
    c,r = client(),client(True)
    c.bag[1].itemID = 12033
    c.A.Scan(c.A)
    r.rank, r.modifier = 265, 5
    r.A.dutyButton.OnClick()
    search(c,r)
    deliver(r,c)
    c.A.rows[1].mine.OnClick()
    deliver(c,r)
    assert r.A.incoming
    assert r.A.incoming.box == 12033
    r.modifier = 0
    r.A.accept.OnClick()
    assert not r.A.accepted and r.packet.startswith("X:")


def test_rogue_columns_and_request_view():
    c,r = pair()
    row = c.A.rows[1]
    assert c.A.rogueHeader.text == "Rogue" and c.A.skillHeader.text == "Skill Level"
    assert c.A.effectiveHeader.text == "Effective Skill Level" and c.A.effectiveHeader.visible
    assert c.A.rogueHeader.visible and c.A.skillHeader.visible and c.A.columnDivider.visible
    assert c.A.rogueHeader.anchor[2] == row.label.anchor[2]
    assert c.A.skillHeader.anchor[2] == row.skill.anchor[2]
    assert row.label.anchor[2] + row.label.width < row.skill.anchor[2]
    assert row.skill.anchor[2] + row.skill.width < row.effective.anchor[2]
    assert row.effective.anchor[2] == c.A.effectiveHeader.anchor[2]
    assert row.effective.anchor[2] + row.effective.width <= c.A.frame.width
    assert -c.A.rows[5].mine.anchor[3] + c.A.rows[5].mine.height < -c.A.next.anchor[3]
    assert row.label.text == r.player and row.skill.text == "175"
    assert row.effective.text == "180" and c.A.effectiveDivider.visible
    row.mine.OnClick()
    assert not c.A.effectiveHeader.visible and not c.A.effectiveDivider.visible and row.effective.text == ""
    assert not c.A.rogueHeader.visible and not c.A.skillHeader.visible and not c.A.columnDivider.visible
    assert row.skill.text == "" and r.player in row.label.text
    c.A.done.OnClick()
    assert c.A.rogueHeader.visible and c.A.skillHeader.visible and c.A.effectiveHeader.visible
    assert row.label.text == "" and row.skill.text == ""


def test_minimap_button():
    g = client()
    button = g.A.minimapButton
    assert button.visible and button.name == "LibDBIcon10_McAwesomeLockpicking"
    button.OnClick(button,"LeftButton")
    assert not g.A.frame.visible
    button.OnClick(button,"LeftButton")
    assert g.A.frame.visible
    button.OnClick(button,"RightButton")
    assert g.opened == NAME
    button.OnDragStart()
    button.OnUpdate()
    button.OnDragStop()
    assert g.changed == NAME and g.provider.exportProfile().minimapAngle == 90
    assert button.anchor[5] == pytest.approx(80)
    assert g.provider.set("showMinimap",False)[0] and not button.visible
    g.provider.reset()
    assert button.visible
    g.provider.set("hideWhileInCombat",True)
    g.A.Event(g.A,"PLAYER_REGEN_DISABLED")
    assert not button.visible
    g.A.Event(g.A,"PLAYER_REGEN_ENABLED")
    assert button.visible


def test_legacy_settings_keep_window_position():
    g = client()
    old = g.provider.exportProfile()
    old.showMinimap,old.minimapAngle = None,None
    old.x,old.scale = 20,.85
    assert g.provider.importProfile(old)[0]
    assert g.A.settings.x == 20 and g.A.settings.scale == .85
    assert g.A.minimapButton.visible


def test_local_rogue():
    g = client(True)
    row = g.A.rows[1]
    assert not row.rogue
    g.A.dutyButton.OnClick()
    assert row.rogue.isPlayer and "You" in row.label.text and "Rill Swift" in row.label.text
    assert not row.pin.visible and g.A.playerPin.visible
    assert not row.mine.visible and not row.theirs.visible
    g.A.Request(g.A,row.rogue,"1")
    assert not g.packet and not g.A.outgoing
    g.A.search.OnClick()
    g.A.ChannelLine(g.A,g.search,"Rill-TestRealm",*([None]*6),"McAwesomeLocks")
    assert not g.packet and g.A.title.text == "Available Rogues  (1)"
    g.A.Select(g.A,g.A.boxes[2])
    g.A.Refresh(g.A)
    assert not row.rogue
    g.rank = 225
    g.A.Tick(g.A)
    assert row.rogue.isPlayer
    g.bag = g.A.boxes
    g.A.Scan(g.A)
    assert not g.A.box and row.rogue.isPlayer
    g.A.dutyButton.OnClick()
    assert not row.rogue


@pytest.mark.parametrize("mode", ["mine", "theirs"])
def test_meeting(mode):
    c, r = pair()
    row = c.A.rows[1]
    assert row.pin.visible and row.rogue.rank == 175
    row[mode].OnClick()
    assert not c.invited and not r.invited
    deliver(c, r)
    assert r.A.incoming.x == .2 and r.A.meetingPin.visible
    r.pos = .8
    r.A.accept.OnClick()
    deliver(r, c)
    assert c.A.outgoing.accepted and c.A.outgoing.x == .8
    c.A.Select(c.A, c.A.boxes[2])
    c.now = 150
    c.A.Tick(c.A)
    assert c.A.meetingPin.visible and not row.pin.visible and c.A.outgoing.box == 4637
    sender, other = (c,r) if mode=="mine" else (r,c)
    assert sender.A.invite.visible and not other.A.invite.visible
    sender.A.invite.OnClick()
    assert sender.invited == other.player
    c.A.done.OnClick()
    deliver(c, r)
    assert not r.A.accepted and not c.A.outgoing


@pytest.mark.parametrize("field,value", [
    ("rank",169), ("zone",43), ("combat",True), ("duty",False), ("zone",None), ("afk",True), ("dead",True)
])
def test_filters(field,value):
    c, r = client(), client(True)
    r.A.dutyButton.OnClick()
    r.A.Tick(r.A)
    (r.A if field=="duty" else r)[field] = value
    search(c,r)
    assert not r.packet


def test_withdrawal_and_stale_skill():
    c,r = pair()
    r.A.dutyButton.OnClick()
    deliver(r,c)
    assert not c.A.rows[1].rogue
    c,r = pair()
    c.A.rows[1].mine.OnClick()
    r.rank = 169
    deliver(c,r)
    deliver(r,c)
    assert not r.A.incoming and not c.A.outgoing


def test_offline_and_expiry():
    c,r = pair()
    c.A.rows[1].mine.OnClick()
    c.A.SystemLine(c.A,"No player named 'Rill Swift' is currently playing.")
    assert not c.A.outgoing and not c.A.rows[1].rogue
    c,r = pair()
    original = r.packet
    c.now = 130
    c.A.Tick(c.A)
    assert not c.A.rows[1].rogue
    c.A.search.OnClick()
    assert r.packet == original
    deliver(r,c)
    assert not c.A.rows[1].rogue


def test_manual_search_and_duty_changes():
    c, r = client(broadcasts=True), client(True)
    assert not c.A.query and not c.broadcast and not c.search
    c.A.search.OnClick()
    assert c.polls == 1 and c.search == "McLock1 " + c.broadcast
    r.A.Receive(r.A, "McLock1", c.broadcast, "CHANNEL", c.player)
    assert not r.packet
    r.A.dutyButton.OnClick()
    c.now = r.now = 135
    c.A.Tick(c.A)
    r.A.Tick(r.A)
    assert c.polls == 1 and not r.packet and not c.A.rows[1].rogue
    c.A.search.OnClick()
    r.A.Receive(r.A, "McLock1", c.broadcast, "CHANNEL", c.player)
    deliver(r, c)
    assert c.A.rows[1].rogue.name == r.player
    r.A.dutyButton.OnClick()
    deliver(r, c)
    assert not c.A.rows[1].rogue and not c.A.rows[1].pin.visible
    r.A.dutyButton.OnClick()
    c.now = r.now = 200
    c.A.Tick(c.A)
    r.A.Tick(r.A)
    assert c.polls == 2 and not c.A.rows[1].rogue
    c.A.search.OnClick()
    r.A.Receive(r.A, "McLock1", c.broadcast, "CHANNEL", c.player)
    deliver(r, c)
    assert c.A.rows[1].rogue.name == r.player


def test_channel_rejection_uses_roster_without_repeating_chat():
    c,r = client(),client(True)
    c.rosterSize = 2
    r.A.dutyButton.OnClick()
    c.A.search.OnClick()
    assert c.search.startswith("McLock1 Q:")
    c.search = None
    c.now = r.now = 103
    c.A.Tick(c.A)
    assert not c.search and c.packet.startswith("Q:") and c.recipient == r.player
    deliver(c,r)
    deliver(r,c)
    assert c.A.rows[1].rogue.name == r.player
    c.packet = None
    c.now = 104
    c.A.Tick(c.A)
    assert not c.packet


@pytest.mark.parametrize("route", ["success", "nil", "chat"])
def test_silent_search_retries_by_whisper_without_a_box(route):
    c, r = client(broadcasts=route != "chat", opened=False), client(True)
    for slot in range(1, len(c.bag) + 1):
        c.bag[slot] = None
    c.noResult = route == "nil"
    c.rosterSize = 2
    r.A.dutyButton.OnClick()
    c.SlashCmdList.MCAWESOMELOCKPICKING("")
    c.A.search.OnClick()
    assert c.A.query.packet.endswith(":42:0")
    c.now = 102
    c.A.Tick(c.A)
    assert not c.packet
    c.now = r.now = 103
    c.A.Tick(c.A)
    assert c.recipient == r.player and c.packet == c.A.query.packet
    deliver(c, r)
    deliver(r, c)
    assert c.A.rows[1].rogue.name == r.player and c.A.rows[1].pin.visible
    c.packet = None
    c.now = 104
    c.A.Tick(c.A)
    assert not c.packet


def test_valid_reply_cancels_pending_whispers():
    c, r = client(broadcasts=True), client(True)
    c.rosterSize = 3
    c.A.search.OnClick()
    r.A.dutyButton.OnClick()
    r.A.Receive(r.A, "McLock1", c.broadcast, "CHANNEL", c.player)
    deliver(r, c)
    c.now = 103
    c.A.Tick(c.A)
    assert not c.packet and not c.A.query.roster


def test_roster_becoming_available_requires_new_search():
    c = client(broadcasts=True)
    c.A.search.OnClick()
    c.now = 103
    c.A.Tick(c.A)
    assert not c.packet and "roster unavailable" in c.A.status.lower()
    c.rosterSize = 2
    c.now = 130
    c.A.Tick(c.A)
    assert not c.A.query and not c.packet and c.polls == 1
    c.A.search.OnClick()
    c.now = 133
    c.A.Tick(c.A)
    assert c.recipient == "Rill Swift" and c.packet == c.broadcast


def test_manual_search_reaches_rogue_when_broadcast_and_roster_fail():
    c, r = client(broadcasts=True), client(True)
    r.rank = 270
    r.A.dutyButton.OnClick()
    c.A.search.OnClick()
    c.now = 103
    c.A.Tick(c.A)
    assert "roster unavailable" in c.A.status.lower() and c.search
    c.A.search.OnClick()
    assert c.search == "McLock1 " + c.broadcast
    args = [None] * 6 + ["McAwesomeLocks", None, None, c.player]
    c.A.ChannelLine(c.A, c.search, c.player, *args)
    c.now = 106
    c.A.Tick(c.A)
    assert "Channel search received" in c.A.status and not c.A.rows[1].rogue
    duty_status = r.A.notice.text
    r.A.ChannelLine(r.A, c.search, "Ada-TestRealm", *args)
    assert r.recipient == "Ada-TestRealm"
    assert r.A.status == r.A.notice.text == duty_status
    deliver(r, c)
    assert c.A.rows[1].skill.text == "270" and c.A.rows[1].pin.visible
    c.search = None
    c.now = 133
    c.A.Tick(c.A)
    assert not c.search


def test_manual_search_reports_missing_echo_and_ignores_stale_lines():
    c = client(broadcasts=True)
    c.A.search.OnClick()
    old = c.search
    c.A.search.OnClick()
    c.A.ChannelLine(c.A, old, c.player, *([None] * 6), "McAwesomeLocks", None, None, c.player)
    c.now = 103
    c.A.Tick(c.A)
    assert "No channel echo" in c.A.status


def test_whisper_fallback_pauses_in_combat_and_stops_on_close():
    c = client(broadcasts=True)
    c.rosterSize = 2
    c.A.search.OnClick()
    c.combat = True
    c.now = 104
    c.A.Tick(c.A)
    assert not c.packet
    c.combat = False
    c.A.frame.Hide(c.A.frame)
    c.A.Tick(c.A)
    assert not c.packet and not c.A.query


def test_live_results_survive_combat_without_searching_again():
    c, r = client(broadcasts=True), client(True)
    r.A.dutyButton.OnClick()
    c.A.search.OnClick()
    r.A.Receive(r.A, "McLock1", c.broadcast, "CHANNEL", c.player)
    deliver(r, c)
    c.now = 129
    c.combat = True
    c.A.Tick(c.A)
    c.combat = False
    c.A.Tick(c.A)
    assert c.polls == 1 and c.A.rows[1].rogue.name == r.player
    assert c.A.rows[1].pin.visible and c.A.query.token in c.broadcast
    assert not c.packet


def test_closing_during_join_cancels_pending_search():
    c = client(channel=0,broadcasts=True)
    c.A.search.OnClick()
    assert c.joining
    c.A.frame.Hide(c.A.frame)
    c.channel = 3
    c.A.Tick(c.A)
    assert not c.broadcast and not c.A.query


def test_open_without_box_then_bag_and_zone_changes():
    c = client(broadcasts=True,opened=False)
    c.bag[1].hasLoot = c.bag[2].hasLoot = c.bag[3].hasLoot = True
    c.A.minimapButton.OnClick(c.A.minimapButton,"LeftButton")
    assert not c.polls and not c.search and not c.A.query
    c.bag[1].hasLoot = False
    c.A.Event(c.A, "BAG_UPDATE_DELAYED")
    c.A.Tick(c.A)
    c.A.nextBox.OnClick()
    assert not c.polls and not c.search and not c.A.query
    c.A.search.OnClick()
    assert c.polls == 1 and c.broadcast.endswith(":42:4637")
    c.zone = 43
    c.A.Event(c.A, "ZONE_CHANGED_NEW_AREA")
    c.A.Tick(c.A)
    assert c.polls == 1 and not c.A.query
    c.A.search.OnClick()
    assert c.polls == 2 and c.broadcast.endswith(":43:4637")
    c.bag[1].hasLoot = True
    c.A.Event(c.A, "BAG_UPDATE_DELAYED")
    c.A.Tick(c.A)
    assert c.polls == 2 and not c.A.query and not c.A.box
    c.A.frame.Hide(c.A.frame)
    c.now = 200
    c.A.Tick(c.A)
    assert c.polls == 2 and not c.A.query


def test_browse_without_boxes_and_live_updates():
    c,r = client(opened=False),client(True,opened=False)
    for player in (c,r):
        player.bag = player.A.boxes
        player.SlashCmdList.MCAWESOMELOCKPICKING("")
        assert not player.A.box and not player.A.query
    c.A.search.OnClick()
    assert c.A.query.box == 0
    r.rank = 270
    r.A.dutyButton.OnClick()
    assert c.search.endswith(":42:0")
    r.A.ChannelLine(r.A,c.search,"Ada-TestRealm",*([None]*6),"McAwesomeLocks")
    deliver(r,c)
    row = c.A.rows[1]
    assert row.label.text == "Rill Swift" and row.skill.text == "270" and row.pin.visible
    assert not row.mine.visible and not row.theirs.visible
    row.nameArea.OnClick()
    assert c.whisperTarget == "Rill-Swift" and not c.packet
    c.A.Request(c.A,row.rogue,"1")
    assert not c.A.outgoing and not c.packet
    r.A.Receive(r.A,"McLock1",f"R:{c.A.query.token}:42:0:1:2000:2500","WHISPER",c.player)
    assert not r.A.incoming
    r.now = c.now = 103
    r.pos = .5
    r.A.Tick(r.A)
    deliver(r,c)
    assert row.rogue.x == .5
    r.A.dutyButton.OnClick()
    deliver(r,c)
    assert not row.rogue and not row.pin.visible


def test_whisper_opens_chat_without_sending_and_ignores_self_and_stale_rows():
    c, r = pair()
    row = c.A.rows[1]
    row.nameArea.OnEnter(row.nameArea)
    assert c.GameTooltip.text == "Click to whisper Rill Swift" and row.pin.halo.visible
    row.nameArea.OnClick()
    assert c.whisperTarget == "Rill-Swift" and not c.packet and not c.A.outgoing
    r.A.rows[1].nameArea.OnClick()
    assert not r.whisperTarget
    c.whisperTarget = None
    c.now = 130
    row.nameArea.OnClick()
    assert not c.whisperTarget


@pytest.mark.parametrize("route", ["native", "legacy", "native draft", "legacy draft", "unavailable"])
def test_whisper_without_chat_addons(route):
    c, _ = pair()
    assert c.McAwesomeChats is None
    c.DEFAULT_CHAT_FRAME = "default"
    c.SELECTED_CHAT_FRAME = "selected"
    c.ChatFrame_SendTell = c.loadstring("return function(name) legacyTarget=name end")()
    c.ChatFrameUtil.OpenChat = c.loadstring("return function(text, frame) draft=text; destination=frame end")()
    c.ChatFrame_OpenChat = c.loadstring("return function(text, frame) oldDraft=text; destination=frame end")()
    if route != "native":
        c.ChatFrameUtil.SendTell = c.loadstring("return function() return false end")()
    if route not in ("native", "legacy"):
        c.ChatFrame_SendTell = c.loadstring("return function() error('unavailable') end")()
    if route in ("legacy draft", "unavailable"):
        c.ChatFrameUtil.OpenChat = c.loadstring("return function() return false end")()
        c.SELECTED_CHAT_FRAME = None
    if route == "unavailable":
        c.ChatFrame_OpenChat = None
    c.A.rows[1].nameArea.OnClick()
    assert not c.packet and not c.invited and not c.A.outgoing
    assert c.whisperTarget == ("Rill-Swift" if route == "native" else None)
    assert c.legacyTarget == ("Rill-Swift" if route == "legacy" else None)
    assert c.draft == ("/w Rill-Swift " if route == "native draft" else None)
    assert c.oldDraft == ("/w Rill-Swift " if route == "legacy draft" else None)
    if route == "native draft":
        assert c.destination == "selected"
    elif route == "legacy draft":
        assert c.destination == "default"
    elif route == "unavailable":
        assert "/w Rill-Swift" in c.A.notice.text


def test_whisper_uses_legacy_composer_and_preserves_remote_realm():
    c, r = pair()
    c.ChatFrameUtil = None
    c.A.search.OnClick()
    reply = f"A:{c.A.query.token}:42:4637:175:0:7000:2500"
    c.A.Receive(c.A, "McLock1", reply, "WHISPER", "Rill-OtherRealm")
    c.ChatFrame_OpenChat = c.loadstring("return function(text) draft=text end")()
    c.A.rows[1].nameArea.OnClick()
    assert c.draft == "/w Rill-OtherRealm "


def test_whispers_leave_invites_to_the_chat_menu():
    c, r = pair()
    status = r.A.notice.text
    for sender in ("Ada-TestRealm", "Another-Player"):
        r.A.Event(r.A, "CHAT_MSG_WHISPER", "Hi", sender)
    assert not r.invited and not r.A.invite.visible
    assert r.A.notice.text == status and not r.A.incoming
    assert r.A.whisperButton is None and r.A.whisperInvite is None
    assert "CHAT_MSG_WHISPER" not in (ROOT / "Core.lua").read_text(encoding="utf8")


def test_all_rogues_selector_and_skill_filter():
    c,r = client(),client(True)
    r.rank = 100
    r.A.dutyButton.OnClick()
    assert c.A.boxLabel.text == "All rogues" and not c.A.query
    c.A.search.OnClick()
    assert c.search.endswith(":42:0")
    c.A.Event(c.A,"BAG_UPDATE_DELAYED")
    assert not c.A.box
    r.A.ChannelLine(r.A,c.search,"Ada-TestRealm",*([None]*6),"McAwesomeLocks")
    deliver(r,c)
    assert c.A.rows[1].skill.text == "100"
    c.A.nextBox.OnClick()
    assert c.A.box.id == 4637 and not c.A.rows[1].rogue
    deliver(r,c)
    assert not c.A.rows[1].rogue
    r.packet = None
    c.A.search.OnClick()
    r.A.ChannelLine(r.A,c.search,"Ada-TestRealm",*([None]*6),"McAwesomeLocks")
    assert not r.packet
    r.rank = 175
    r.A.ChannelLine(r.A,c.search,"Ada-TestRealm",*([None]*6),"McAwesomeLocks")
    deliver(r,c)
    assert c.A.rows[1].mine.visible and c.A.rows[1].theirs.visible
    c.A.previousBox.OnClick()
    assert c.A.boxLabel.text == "All rogues" and not c.A.query
    c.A.search.OnClick()
    assert c.search.endswith(":42:0")


def test_join_and_group_permissions():
    c = client(channel=0,broadcasts=True)
    assert not c.joining and not c.search
    c.A.search.OnClick()
    assert c.joining and not c.search
    c.channel = 1
    c.A.Tick(c.A)
    assert c.broadcast.startswith("Q:") and c.polls == 1
    c,r = pair()
    c.grouped = True
    c.A.rows[1].mine.OnClick()
    assert not c.A.outgoing
    c.A.rows[1].theirs.OnClick()
    deliver(c,r)
    r.grouped = True
    r.A.accept.OnClick()
    assert r.A.incoming and not r.A.accepted


def test_overlay_catalog():
    g = client()
    assert len(list(g.A.mapOverlays)) == 84
    for _,pieces in g.A.mapOverlays.items():
        for _,piece in pieces.items():
            width, height = piece[3], piece[4]
            assert len(piece) == 4 + ((width+255)//256)*((height+255)//256)
            assert all(piece[i] > 0 for i in range(5,len(piece)+1))


def test_full_elwynn_without_discovery():
    g = client(True)
    g.A.dutyButton.OnClick()
    g.zone,g.artID = 1429,1228
    g.mapWidth,g.mapHeight = 1002,668
    g.A.Event(g.A,"ZONE_CHANGED_NEW_AREA")
    assert g.A.fullTerrain
    assert len(g.A.overlays) == 18
    assert all(tile.visible for _,tile in g.A.overlays.items())
    first = g.A.overlays[1]
    assert first.file == 271560
    assert first.anchor[2] == pytest.approx(422*320/1002)
    assert first.anchor[3] == pytest.approx(-332*320/1002)
    assert first.uv[2] == pytest.approx(225/256)
    assert first.uv[4] == pytest.approx(220/256)
    edge = g.A.overlays[12]
    assert edge.file == 271583 and edge.uv[2] == pytest.approx(50/64)
    assert g.A.overlays[18].file == 2212716
    assert g.A.playerPin.anchor[4] == pytest.approx(.7*g.A.canvas.width)
    assert g.A.playerPin.anchor[5] == pytest.approx(-.25*g.A.canvas.height)
    g.zone,g.artID = 1453,99999
    g.A.Event(g.A,"ZONE_CHANGED_NEW_AREA")
    assert not g.A.fullTerrain and all(not tile.visible for _,tile in g.A.overlays.items())
    g.explored = True
    g.A.Event(g.A,"MAP_EXPLORATION_UPDATED")
    assert g.A.overlays[1].visible and g.A.overlays[1].file == 999
    assert not g.A.overlays[2].visible
    g.explored = False
    g.A.Event(g.A,"MAP_EXPLORATION_UPDATED")
    assert not g.A.overlays[1].visible


def test_map_cache_and_zone_change():
    c,r = pair()
    art = c.C_Map.GetMapArtLayerTextures
    c.C_Map.GetMapArtLayerTextures = None
    c.A.artMap = None
    c.A.Refresh(c.A)
    assert c.A.grid.visible and c.A.rows[1].pin.visible
    c.A.rows[1].pin.OnEnter()
    assert c.GameTooltip.line == "70.0, 25.0   ~500 yd"
    c.C_Map.GetMapArtLayerTextures = art
    c.A.Tick(c.A)
    assert c.A.rows[1].pin.visible and not c.A.grid.visible
    r.zone = 43
    r.A.Tick(r.A)
    deliver(r,c)
    assert not c.A.rows[1].rogue


def test_gold_dots_and_hover():
    c,r = pair()
    row = c.A.rows[1]
    assert row.pin.anchor[4] == pytest.approx(.7 * c.A.canvas.width)
    assert row.pin.anchor[5] == pytest.approx(-.25 * c.A.canvas.height)
    assert not c.A.playerPin.visible
    row.pin.OnEnter()
    assert c.GameTooltip.text == r.player and row.pin.halo.visible
    assert c.GameTooltip.line == "70.0, 25.0   ~500 yd"
    assert row.label.text == r.player and row.skill.text == "175"
    row.pin.OnLeave()
    assert not row.pin.halo.visible
    row.nameArea.OnEnter()
    assert row.pin.halo.visible
    row.nameArea.OnLeave()
    r.A.playerPin.OnEnter()
    assert r.GameTooltip.text == "You"
    c.zone = None
    c.A.Tick(c.A)
    assert c.packet.startswith("X:") and ":42:" in c.packet
    deliver(c,r)
    assert not list(r.A.offers)
    assert not c.A.playerPin.visible and not row.pin.visible and not c.A.grid.visible


def test_empty_map_and_local_eligibility():
    g = client(True)
    g.bag = g.A.rogues
    g.A.Scan(g.A)
    assert g.A.title.text == "Available Rogues  (0)"
    assert not g.A.playerPin.visible and not g.A.meetingPin.visible and g.A.legend.text == ""
    assert all(not row.pin.visible for _,row in g.A.rows.items())
    g.A.dutyButton.OnClick()
    assert g.A.playerPin.visible
    g.pos = .4
    g.A.Tick(g.A)
    assert g.A.playerPin.anchor[4] == pytest.approx(.4 * g.A.canvas.width)
    g.afk = True
    g.A.Tick(g.A)
    assert not g.A.playerPin.visible and not g.A.rows[1].rogue
    g.afk = False
    g.A.dutyButton.OnClick()
    assert not g.A.playerPin.visible


def test_live_positions_during_search():
    c, r = pair()
    r.pos = .5
    r.now = c.now = 102
    r.A.Tick(r.A)
    assert r.packet.startswith("A:")
    r.now = c.now = 103
    r.A.Tick(r.A)
    assert r.packet.startswith("M:")
    deliver(r, c)
    c.A.Tick(c.A)
    row = c.A.rows[1]
    assert row.rogue.x == .5
    row.pin.OnEnter()
    assert c.GameTooltip.line == "50.0, 25.0   ~300 yd"
    assert row.pin.anchor[4] == pytest.approx(.5 * c.A.canvas.width)
    row.mine.OnClick()
    deliver(c, r)
    assert r.A.incoming and not r.A.playerPin.visible


def test_manual_results_expire_once_even_with_movement():
    c, r = client(broadcasts=True), client(True)
    c.player, r.player = "Gamann Zealhearth", "Gyggles Stormchaser"
    r.rank = 270
    r.A.dutyButton.OnClick()
    c.A.search.OnClick()
    r.A.ChannelLine(r.A, c.search, "Gamann-TestRealm", *([None] * 6), "McAwesomeLocks")
    deliver(r, c)
    row = c.A.rows[1]
    assert c.A.title.text == "Available Rogues  (1)"
    r.packet = None
    for elapsed in (8, 15, 20, 28):
        c.now = r.now = 100 + elapsed
        c.A.Tick(c.A)
        r.A.Tick(r.A)
        assert row.label.text == r.player and row.pin.visible
        assert not c.packet and not r.packet and c.polls == 1
    r.pos = .3
    r.now = c.now = 129
    r.A.Tick(r.A)
    assert r.packet.startswith("M:")
    c.A.Receive(c.A, "McLock1", r.packet, "WHISPER", "Gyggles-Stormchaser")
    assert row.rogue.x == .3 and row.label.text == r.player
    c.now = r.now = 130
    c.A.Tick(c.A)
    r.A.Tick(r.A)
    assert not c.A.query and not list(r.A.offers)
    assert not row.rogue and not row.pin.visible
    assert c.A.title.text == "Available Rogues  (0)"
    deliver(r, c)
    c.now = 160
    c.A.Tick(c.A)
    assert c.polls == 1 and not row.rogue
    c.A.search.OnClick()
    r.A.ChannelLine(r.A, c.search, "Gamann-TestRealm", *([None] * 6), "McAwesomeLocks")
    deliver(r, c)
    assert c.polls == 2 and row.label.text == r.player and row.pin.visible
    r.A.dutyButton.OnClick()
    c.A.Receive(c.A, "McLock1", r.packet, "WHISPER", "Gyggles-Stormchaser")
    assert not row.rogue and not row.pin.visible


def test_ignored_updates_and_disconnect():
    c,r = pair()
    r.now = c.now = 103
    r.pos = .4
    r.A.Tick(r.A)
    c.A.Receive(c.A,"McLock1",r.packet,"WHISPER","Stranger")
    assert not c.A.rows[2].rogue
    c.A.Receive(c.A,"McLock1",r.packet,"WHISPER","Rill Other")
    assert c.A.rows[1].rogue.x == .7
    deliver(r,c)
    assert c.A.rows[1].rogue.x == .4
    c.now = 124
    c.A.Tick(c.A)
    assert c.A.rows[1].label.text == r.player
    c.now = 130
    c.A.Tick(c.A)
    deliver(r,c)
    assert not c.A.rows[1].rogue and not c.A.rows[1].pin.visible


@pytest.mark.parametrize("action", ["close","switch"])
def test_unsubscribe(action):
    c,r = pair()
    if action == "close":
        c.A.frame.Hide(c.A.frame)
    else:
        c.A.Select(c.A,c.A.boxes[2])
    assert c.packet.startswith("X:")
    deliver(c,r)
    assert not list(r.A.offers)
    r.pos = .5
    r.now = 105
    r.A.Tick(r.A)
    assert r.packet.startswith("A:")
    deliver(r,c)
    assert not c.A.query and not list(c.A.rogues)


def test_self_and_stale_replies():
    c,r = pair()
    c.A.search.OnClick()
    deliver(r,c)
    assert not c.A.rows[1].rogue
    token = c.A.query.token
    for sender, payload in [("Ada-TestRealm","175:0:1:1"),("Rill","169:0:1:1"),("Rill","0:5:1:1"),
                            ("Rill","175:0:10001:1"),("Rill","175:9999:1:1"),("Rill","175:1:1")]:
        c.A.Receive(c.A,"McLock1",f"A:{token}:42:4637:{payload}","WHISPER",sender)
        assert not c.A.rows[1].rogue


def test_forever_surname_and_short_whisper():
    c,r = client(),client(True)
    r.player,r.surname = "Rill","Swift"
    r.A.dutyButton.OnClick()
    assert "Rill Swift" in r.A.rows[1].label.text
    r.fullName = "Rill Swift"
    search(c,r)
    deliver(r,c)
    assert c.packet.startswith("N:") and c.recipient == "Rill"
    for sender, suffix in [("Other","Rill Swift"),("Rill","Other Swift"),("Rill","Rill |cffff0000")]:
        c.A.Receive(c.A,"McLock1",f"N:{c.A.query.token}:42:4637:{suffix}","WHISPER",sender)
        assert c.A.rows[1].rogue.name == "Rill"
    deliver(c,r)
    deliver(r,c)
    assert c.A.rows[1].rogue.name == "Rill Swift"
    c.A.rows[1].nameArea.OnClick()
    assert c.whisperTarget == "Rill-Swift"
    r.now = c.now = 103
    r.pos = .6
    r.A.Tick(r.A)
    deliver(r,c)
    assert "Rill Swift" in c.A.rows[1].label.text
    c.A.rows[1].mine.OnClick()
    assert c.recipient == "Rill"
    deliver(c,r)
    r.A.accept.OnClick()
    deliver(r,c)
    assert "Rill Swift" in c.A.rows[1].label.text


def test_guid_preserves_surname_and_realm_routing():
    c,r = client(),client(True)
    r.A.dutyButton.OnClick()
    search(c,r)
    c.guidName,c.guidRealm = "Rill Swift","Test Realm"
    c.A.Receive(c.A,"McLock1",r.packet,"WHISPER","Rill-TestRealm",*([None]*7),"other-guid")
    assert c.A.rows[1].rogue.name == "Rill Swift"
    assert c.A.rows[1].rogue.target == "Rill-TestRealm"
    assert not c.packet
    c.A.search.OnClick()
    c.guidName = "Rill"
    reply = f"A:{c.A.query.token}:42:4637:175:0:7000:2500"
    c.A.Receive(c.A,"McLock1",reply,"WHISPER","Rill Swift",*([None]*7),"other-guid")
    assert c.A.rows[1].rogue.name == "Rill Swift"


def test_decline_and_timeout():
    c,r = pair()
    c.A.rows[1].mine.OnClick()
    deliver(c,r)
    r.A.decline.OnClick()
    deliver(r,c)
    assert not c.A.outgoing and not r.A.incoming
    c,r = pair()
    c.A.rows[1].mine.OnClick()
    c.now = 131
    c.A.Tick(c.A)
    assert not c.A.outgoing and not c.A.meetingPin.visible


def test_settings_and_colors():
    g = client()
    p = g.provider
    g.A.RegisterSettings(g.A)
    assert not p.get("hideWhileInCombat")
    assert "## Title: Lockpick Finder" in TOC
    assert p.id == NAME and p.label == "Lockpick Finder"
    assert g.A.headings[1].text == "Lockpick Finder"
    g.A.minimapButton.OnEnter(g.A.minimapButton)
    assert g.GameTooltip.text == "Lockpick Finder"
    assert g.A.headings[6].text == "Effective Skill Level"
    assert g.A.headings[7].text == "Lockpick Finder Options"
    assert g.A.headings[1].red == .34
    for table, red in [(g.RAID_CLASS_COLORS,.5),(g.CUSTOM_CLASS_COLORS,.8)]:
        table.MAGE = g.C_Map.GetPlayerMapPosition()
        table.MAGE.r,table.MAGE.g,table.MAGE.b = red,0,0
        g.A.Event(g.A,"PLAYER_ENTERING_WORLD")
        assert all(h.red==red for _,h in g.A.headings.items())
    snapshot = p.exportProfile()
    snapshot.scale = 10
    assert p.preflightImport(snapshot)[0] and p.get("scale")==1
    assert p.importProfile(snapshot)[0] and p.get("scale")==1.25
    snapshot.scale = "broken"
    assert not p.importProfile(snapshot)[0]
    assert p.set("hideWhileInCombat",True)[0]
    g.A.Event(g.A,"PLAYER_REGEN_DISABLED")
    assert not g.A.frame.visible
    g.A.Event(g.A,"PLAYER_REGEN_ENABLED")
    assert g.A.frame.visible
    g.SlashCmdList.MCAWESOMELOCKPICKING("options")
    assert g.opened == NAME
