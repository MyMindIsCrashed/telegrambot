import time

def human_sec(sec):
    m, s = divmod(sec, 60)
    h, m = divmod(m, 60)
    if h: return f"{h}ч {m}м"
    if m: return f"{m}м {s}с"
    return f"{s}с"
