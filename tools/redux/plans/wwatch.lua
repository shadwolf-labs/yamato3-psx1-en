-- Write watch: log writes to YM_ADDR .. YM_ADDR+YM_W (hex) from frame 1 (boot or state) while pressing YM_KEYS
-- (as keys.lua, YM_T0 / YM_GAP). Needs YM_REDUX_ARGS="-interpreter -debugger".
local t0 = tonumber(os.getenv("YM_T0") or "1")
local gap = tonumber(os.getenv("YM_GAP") or "2")
local p = { { frame = tonumber(os.getenv("YM_BPF") or "1"), bp = tonumber(os.getenv("YM_ADDR"), 16), kind = "Write",
              width = tonumber(os.getenv("YM_W"), 16), max = tonumber(os.getenv("YM_BPMAX") or "30") } }
local f, i = t0 * 60, 0
for k in string.gmatch(os.getenv("YM_KEYS") or "WAIT", "[^,]+") do
    i = i + 1
    p[#p + 1] = { frame = f - 2, shot = string.format("k%02d", i) }
    if k ~= "WAIT" then p[#p + 1] = { frame = f, press = k } end
    f = f + gap * 60
end
p[#p + 1] = { frame = f, shot = "end", state = "end" }
p[#p + 1] = { frame = f + 1, quit = true }
return p
