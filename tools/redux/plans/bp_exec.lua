-- From a save state (YM_LOAD): print calls to YM_ADDR (exec breakpoint) while pressing Circle YM_N times.
local p = { { frame = 2, bp = tonumber(os.getenv("YM_ADDR")), max = tonumber(os.getenv("YM_BPMAX") or "300") } }
for i = 0, tonumber(os.getenv("YM_N") or "3") - 1 do
    p[#p + 1] = { frame = 10 + i * 120, press = "CIRCLE" }
    p[#p + 1] = { frame = 8 + i * 120, shot = string.format("e%02d", i) }
end
p[#p + 1] = { frame = 20 + tonumber(os.getenv("YM_N") or "3") * 120, quit = true }
return p
