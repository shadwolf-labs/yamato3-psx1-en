-- Let the game run with no input for 3 minutes (logos, opening, attract), screenshots every 6 s.
local p = {}
for t = 6, 180, 6 do p[#p + 1] = { frame = t * 60, shot = string.format("t%03d", t) } end
p[#p + 1] = { frame = 180 * 60 + 1, quit = true }
return p
