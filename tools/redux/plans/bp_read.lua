-- From a save state (YM_LOAD): watch reads of a memory range (YM_ADDR, YM_LEN) while pressing Circle.
local a = tonumber(os.getenv("YM_ADDR"))
local n = tonumber(os.getenv("YM_LEN") or "4")
local p = { { frame = 2, bp = a, kind = "Read", width = n, max = tonumber(os.getenv("YM_BPMAX") or "200") } }
for i = 0, 2 do
    p[#p + 1] = { frame = 10 + i * 120, press = "CIRCLE" }
end
p[#p + 1] = { frame = 400, quit = true }
return p
