-- From a save state taken just before a button press: press YM_KEY (default CIRCLE) at once, then a screenshot
-- every YM_STEP frames (default 4) for YM_FRAMES frames (default 160), to count letters typed per frame.
local step = tonumber(os.getenv("YM_STEP") or "4")
local n = tonumber(os.getenv("YM_FRAMES") or "160")
local p = { { frame = 2, press = os.getenv("YM_KEY") or "CIRCLE" } }
for f = step, n, step do p[#p + 1] = { frame = f, shot = string.format("t%03d", f) } end
p[#p + 1] = { frame = n + 1, quit = true }
return p
