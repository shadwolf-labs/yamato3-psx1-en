-- Boot, title menu (state "title" at 45 s), DOWN x3 to 永遠のジュラ編, open it, then YM_N presses of YM_KEY
-- (default CIRCLE) every YM_GAP seconds (default 3), a screenshot before each; state every 10 presses.
local N = tonumber(os.getenv("YM_N") or "40")
local GAP = tonumber(os.getenv("YM_GAP") or "3")
local KEY = os.getenv("YM_KEY") or "CIRCLE"
local p = {}
p[#p + 1] = { frame = 45 * 60, state = "title", shot = "title" }
p[#p + 1] = { frame = 46 * 60, press = "DOWN" }
p[#p + 1] = { frame = 47 * 60, press = "DOWN" }
p[#p + 1] = { frame = 48 * 60, press = "DOWN" }
p[#p + 1] = { frame = 49 * 60 - 2, shot = "menu" }
p[#p + 1] = { frame = 49 * 60, press = "CIRCLE" }
local f = 53 * 60
for i = 1, N do
    p[#p + 1] = { frame = f - 2, shot = string.format("j%02d", i) }
    if i % 10 == 0 then p[#p + 1] = { frame = f - 1, state = string.format("j%02d", i) } end
    p[#p + 1] = { frame = f, press = KEY }
    f = f + GAP * 60
end
p[#p + 1] = { frame = f, quit = true }
return p
