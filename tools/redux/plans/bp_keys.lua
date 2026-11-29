-- From a state: log calls to YM_ADDR (exec breakpoint, RECT at a0) while pressing YM_KEYS (as keys.lua). Needs
-- YM_REDUX_ARGS="-interpreter -debugger".
local gap = tonumber(os.getenv("YM_GAP") or "2")
local p = { { frame = 1, bp = tonumber(os.getenv("YM_ADDR")), max = tonumber(os.getenv("YM_BPMAX") or "200"), a0bytes = 8, notra = tonumber(os.getenv("YM_NOTRA") or "0") } }
local f, i = 3, 0
for k in string.gmatch(os.getenv("YM_KEYS") or "", "[^,]+") do
    i = i + 1
    p[#p + 1] = { frame = f - 2, shot = string.format("k%02d", i) }
    if k ~= "WAIT" then p[#p + 1] = { frame = f, press = k } end
    f = f + gap * 60
end
p[#p + 1] = { frame = f, shot = "end", dump = "end" }
p[#p + 1] = { frame = f + 1, quit = true }
return p
