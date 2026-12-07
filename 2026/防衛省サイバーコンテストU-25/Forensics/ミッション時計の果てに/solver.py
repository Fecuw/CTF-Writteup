import angr

proj = angr.Project("./himorogi", auto_load_libs=False)

# 途中のバナー出力 puts 相当(0x40b490)は邪魔なので潰す
proj.hook(0x40b490, angr.SIM_PROCEDURES['stubs']['ReturnUnconstrained']())

CHECK = 0x40172f          # 時計チェックの直前
DONE  = 0x4018fa          # 復元ループが終わってバッファが埋まった地点

state = proj.factory.blank_state(addr=CHECK)

# ★ ミッション時計を上限値にセット → je で 0x4017d2 へ分岐
state.mem[0x4a50d8].uint64_t = 0xffffffffffffffff

simgr = proj.factory.simulation_manager(state)
simgr.explore(find=DONE)

s   = simgr.found[0]
buf = s.regs.r13                       # 出力バッファ先頭(mov %rsp,%r13 で確定)
data = s.solver.eval(s.memory.load(buf, 0xd4), cast_to=bytes)
print(data.split(b"\x00")[0].decode(errors="replace"))
