-- From a save state: press YM_KEYS (space-separated; WAIT = no press) every YM_GAP frames (default 90), a
-- screenshot every 30 frames (t<frame>), and log each distinct glyph drawn by the main font ($80112728, a1 =
-- code) for tools/glyphcheck.py (needs YM_REDUX_ARGS="-interpreter -debugger"; YM_NOBP=1 skips the log).
local gap = tonumber(os.getenv("YM_GAP") or "90")
local p = {}
if not os.getenv("YM_NOBP") then p[#p + 1] = { frame = 2, bp = 0x80112728, max = 5000, uniq = "a1" } end
local f = 30
for k in string.gmatch(os.getenv("YM_KEYS") or "", "%S+") do
    f = f + gap
    if k ~= "WAIT" then p[#p + 1] = { frame = f, press = k } end
end
for s = 30, f + 120, 30 do p[#p + 1] = { frame = s, shot = string.format("t%05d", s) } end
p[#p + 1] = { frame = f + 150, quit = true }
return p
