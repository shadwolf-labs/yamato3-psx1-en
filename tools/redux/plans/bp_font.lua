-- From a save state (YM_LOAD): break on the font routine for N frames while pressing Circle a few times.
-- Prints each call (a0 = character code, ra = caller). Run with YM_REDUX_ARGS="-interpreter -debugger".
local p = { { frame = 2, bp = 0x80168A8C, max = 400 } }
for i = 0, 7 do
    p[#p + 1] = { frame = 10 + i * 120, press = "CIRCLE" }
    p[#p + 1] = { frame = 8 + i * 120, shot = string.format("b%02d", i) }
end
p[#p + 1] = { frame = 1000, quit = true }
return p
