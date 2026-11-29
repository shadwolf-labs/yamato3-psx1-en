-- (Game 3: glyph routine $80112728 = Saraba $801121AC, tools/match.py.) From a save state: log each distinct glyph code drawn by the main font ($80112728, a1 = code) while pressing
-- the keys in YM_KEYS ("KEY@frame ..." or plain keys 2 s apart; default Circle every 2 s for YM_N presses), with
-- a screenshot before each press. Needs -debugger; keep runs under ~12000 frames. Output: tools/glyphcheck.py.
local p = { { frame = 2, bp = 0x80112728, max = 5000, uniq = "a1" } }
if os.getenv("YM_LOADFILE") then p[#p + 1] = { frame = 1, load = os.getenv("YM_LOADFILE"), addr = tonumber(os.getenv("YM_LOADADDR")) } end
local f = 20
local keys = os.getenv("YM_KEYS")
if keys then
    for k in string.gmatch(keys, "%S+") do
        f = f + 120
        p[#p + 1] = { frame = f - 3, shot = string.format("g%05d", f) }
        if k ~= "WAIT" then p[#p + 1] = { frame = f, press = k } end
    end
else
    for i = 1, tonumber(os.getenv("YM_N") or "60") do
        f = f + 120
        p[#p + 1] = { frame = f - 3, shot = string.format("g%05d", f) }
        p[#p + 1] = { frame = f, press = "CIRCLE" }
    end
end
p[#p + 1] = { frame = f + 60, quit = true }
return p
