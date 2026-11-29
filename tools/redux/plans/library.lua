-- Boot, title menu (state "title" at 45 s), DOWN to the reference library (資料集), open it, then browse:
-- YM_KEYS = comma-separated presses after opening (default some CIRCLE/DOWN), one every 3 s, a shot before each.
local p = {}
p[#p + 1] = { frame = 45 * 60, state = "title", shot = "title" }
p[#p + 1] = { frame = 46 * 60, press = "DOWN" }
p[#p + 1] = { frame = 47 * 60, press = "CIRCLE" }
local keys = os.getenv("YM_KEYS") or "CIRCLE,CIRCLE,DOWN,CIRCLE,CIRCLE,CIRCLE,DOWN,DOWN,CIRCLE,CIRCLE,CROSS,CROSS,DOWN,CIRCLE,CIRCLE,CIRCLE"
local f = 51 * 60
local i = 0
for k in string.gmatch(keys, "[^,]+") do
    i = i + 1
    p[#p + 1] = { frame = f - 2, shot = string.format("k%02d", i) }
    p[#p + 1] = { frame = f, press = k }
    f = f + 180
end
p[#p + 1] = { frame = f, shot = "last", state = "last" }
p[#p + 1] = { frame = f + 1, quit = true }
return p
