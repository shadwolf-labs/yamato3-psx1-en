-- Boot (or a state) and take a screenshot every YM_STEP seconds (default 1) from YM_FROM to YM_TO seconds.
local a = tonumber(os.getenv("YM_FROM") or "0")
local b = tonumber(os.getenv("YM_TO") or "60")
local st = tonumber(os.getenv("YM_STEP") or "1")
local p = {}
local t = a
while t <= b do p[#p + 1] = { frame = math.floor(t * 60), shot = string.format("s%04d", math.floor(t * 10)) }; t = t + st end
p[#p + 1] = { frame = math.floor(b * 60) + 2, quit = true }
return p
