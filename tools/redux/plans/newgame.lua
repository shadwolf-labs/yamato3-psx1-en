-- Title (save state) -> NEW GAME (START), then Circle every 2 s with a screenshot just before each press.
-- YM_T0 = second the title menu is up (default 125). YM_N = number of presses (default 60).
local T0 = tonumber(os.getenv("YM_T0") or "125")
local N = tonumber(os.getenv("YM_N") or "60")
local p = {}
p[#p + 1] = { frame = T0 * 60, state = "title" }
p[#p + 1] = { frame = (T0 + 1) * 60, press = "START" }
p[#p + 1] = { frame = (T0 + 3) * 60, shot = "after_start" }
p[#p + 1] = { frame = (T0 + 4) * 60, press = "CIRCLE" }
local f = (T0 + 7) * 60
for i = 1, N do
    p[#p + 1] = { frame = f - 2, shot = string.format("n%02d", i) }
    if i % 10 == 0 then p[#p + 1] = { frame = f - 1, dump = string.format("n%02d", i), state = string.format("n%02d", i) } end
    p[#p + 1] = { frame = f, press = "CIRCLE" }
    f = f + 120
end
p[#p + 1] = { frame = f, quit = true }
return p
