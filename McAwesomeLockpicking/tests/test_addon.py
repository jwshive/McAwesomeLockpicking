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
C_ChatInfo = {
    RegisterAddonMessagePrefix=function(tag) return tag=="McLock1" end,
    SendChatMessage=function(line,route,lang,id) assert(route=="CHANNEL" and id==channel); search=line end,
    SendAddonMessage=function(tag,msg,route,target)
        assert(tag=="McLock1" and route=="WHISPER")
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


def client(rogue=False):
    lua = LuaRuntime()
    lua.execute(MOCK)
    g = lua.globals()
    g.player = "Rill Swift" if rogue else "Ada"
    g.pos = .7 if rogue else .2
    g.A = lua.table()
    for name in FILES:
        lua.execute((ROOT / name).read_text(encoding="utf8"), NAME, g.A)
    lua.execute(f'A:Event("ADDON_LOADED","{NAME}")')
    g["class"] = "ROGUE" if rogue else "MAGE"
    lua.execute('A:Event("PLAYER_LOGIN"); SlashCmdList.MCAWESOMELOCKPICKING("")')
    return g


def deliver(source, dest):
    dest.A.Event(dest.A, "CHAT_MSG_ADDON", "McLock1", source.packet, "WHISPER", source.player)


def search(customer, rogue):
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
    assert FILES == ["Core.lua", "Finder.lua", "MapOverlays.lua", "UI.lua", "Configurator.lua"]
    g = client()
    assert len(g.A.boxes) == 2 and g.A.box.count == 2
    assert len(list(g.A.required)) == 23 and g.A.required[241233] == 305
    assert len(g.A.tiles) == 4 and g.A.frame.visible
    assert not g.A.dutyButton.visible


@pytest.mark.parametrize("base,bonus,gloves,total", [
    (270, 5, 4248, 275), (270, 4, 273824, 274), (270, 0, None, 270),
    (275, 0, 4248, 275), (275, None, 4248, 275), (300, 5, 4248, 305),
    (270, -5, None, 265),
])
def test_effective_skill_once(base,bonus,gloves,total):
    g = client(True)
    g.rank, g.modifier, g.gloves = base, bonus, gloves
    g.tempPoints = bonus
    assert g.A.Skill(g.A)[0] == total


def test_skill_sources_are_alternatives():
    g = client(True)
    g.rank, g.modifier = 270, 5
    assert g.A.Skill(g.A)[0] == 275
    g.C_SkillInfo = None
    assert g.A.Skill(g.A) == (275,270,5)
    g.modifier = 0
    assert g.A.Skill(g.A) == (270,270,0)


def test_gloves_change_availability_and_search_reply():
    c,r = client(),client(True)
    c.bag[1].itemID = 12033
    c.A.Select(c.A,None)
    r.rank = 270
    r.A.dutyButton.OnClick()
    search(c,r)
    assert not r.packet
    r.gloves, r.modifier = 4248, 5
    r.A.Event(r.A,"PLAYER_EQUIPMENT_CHANGED",10)
    assert r.A.rows[1].skill.text == "275 (270+5)"
    search(c,r)
    deliver(r,c)
    assert c.A.rows[1].rogue.rank == 275
    r.gloves, r.modifier = None, 0
    r.A.Event(r.A,"SKILL_LINES_CHANGED")
    assert r.packet.startswith("X:")
    deliver(r,c)
    assert not c.A.rows[1].rogue and not c.A.rows[1].pin.visible


def test_gear_removed_before_acceptance():
    c,r = client(),client(True)
    c.bag[1].itemID = 12033
    c.A.Select(c.A,None)
    r.rank, r.modifier = 270, 5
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
    assert c.A.rogueHeader.visible and c.A.skillHeader.visible and c.A.columnDivider.visible
    assert c.A.rogueHeader.anchor[2] == row.label.anchor[2]
    assert c.A.skillHeader.anchor[2] == row.skill.anchor[2]
    assert row.label.anchor[2] + row.label.width < row.skill.anchor[2]
    assert row.skill.anchor[2] + row.skill.width <= c.A.frame.width
    assert -c.A.rows[5].mine.anchor[3] + c.A.rows[5].mine.height < -c.A.next.anchor[3]
    assert row.label.text == r.player and row.skill.text == "175"
    row.mine.OnClick()
    assert not c.A.rogueHeader.visible and not c.A.skillHeader.visible and not c.A.columnDivider.visible
    assert row.skill.text == "" and r.player in row.label.text
    c.A.done.OnClick()
    assert c.A.rogueHeader.visible and c.A.skillHeader.visible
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
    assert not g.packet and g.A.title.text == "Available rogues  (1)"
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
    ("rank",174), ("zone",43), ("combat",True), ("duty",False), ("zone",None), ("afk",True), ("dead",True)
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
    r.rank = 174
    deliver(c,r)
    deliver(r,c)
    assert not r.A.incoming and not c.A.outgoing


def test_offline_and_expiry():
    c,r = pair()
    c.A.rows[1].mine.OnClick()
    c.A.SystemLine(c.A,"No player named 'Rill Swift' is currently playing.")
    assert not c.A.outgoing and not c.A.rows[1].rogue
    c,r = pair()
    c.now = 146
    c.A.Tick(c.A)
    deliver(r,c)
    assert not c.A.rows[1].rogue


def test_join_and_group_permissions():
    c = client()
    c.channel = 0
    c.A.search.OnClick()
    assert c.joining and not c.search
    c.channel = 1
    c.A.Tick(c.A)
    c.A.search.OnClick()
    assert c.search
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
    assert g.A.title.text == "Available rogues  (0)"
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


def test_live_positions_and_renewal():
    c,r = pair()
    query = c.search
    r.pos = .5
    r.now = c.now = 102
    r.A.Tick(r.A)
    assert r.packet.startswith("A:")
    for now in [103,111,119,127,135,143,151]:
        r.now = c.now = now
        r.A.Tick(r.A)
        assert r.packet.startswith("M:")
        deliver(r,c)
        c.A.Tick(c.A)
        if c.packet and c.packet.startswith("K:"):
            deliver(c,r)
            c.packet = None
    row = c.A.rows[1]
    assert c.search == query and row.rogue.x == .5
    row.pin.OnEnter()
    assert c.GameTooltip.line == "50.0, 25.0   ~300 yd"
    assert row.pin.anchor[4] == pytest.approx(.5 * c.A.canvas.width)
    row.mine.OnClick()
    deliver(c,r)
    assert r.A.incoming and not r.A.playerPin.visible


def test_ignored_updates_and_disconnect():
    c,r = pair()
    r.now = c.now = 103
    r.pos = .4
    r.A.Tick(r.A)
    c.A.Receive(c.A,"McLock1",r.packet,"WHISPER","Stranger")
    assert not c.A.rows[2].rogue
    deliver(r,c)
    assert c.A.rows[1].rogue.x == .4
    c.now = 124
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
    for sender, payload in [("Ada-TestRealm","175:1:1"),("Rill","174:1:1"),("Rill","175:10001:1")]:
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
    c.A.Receive(c.A,"McLock1",r.packet.replace("1000001","1000002"),"WHISPER","Rill Swift",*([None]*7),"other-guid")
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
    assert g.A.headings[1].text == "McAwesome Lockpicking"
    assert g.A.headings[6].text == "McAwesome Lockpicking Options"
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
