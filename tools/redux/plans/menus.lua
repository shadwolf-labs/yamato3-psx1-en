-- Title screen menus: YM_KEYS = comma-separated presses after the title appears (default DOWN,CIRCLE),
-- one screenshot before each press and three after the last.
local keys = os.getenv("YM_KEYS") or "DOWN,CIRCLE"
local p = {}
local f = tonumber(os.getenv("YM_T0") or "133") * 60
local i = 0
for k in string.gmatch(keys, "[^,]+") do
    i = i + 1
    p[#p + 1] = { frame = f - 2, shot = string.format("m%02d", i) }
    p[#p + 1] = { frame = f, press = k }
    f = f + 90
end
for j = 1, 3 do
    p[#p + 1] = { frame = f + j * 60, shot = string.format("m%02d_%d", i, j) }
end
p[#p + 1] = { frame = f + 240, quit = true }
return p
