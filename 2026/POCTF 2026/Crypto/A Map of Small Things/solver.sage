
p = 17759930830448937043

E = EllipticCurve(GF(p), [1, 0])

G = E(2, 2130375071143573863)
Q = E(16647407186595411614, 8252629392229455033)

n = G.order()
print("[+] Order:", n)
print("[+] Factors:", factor(n))

K = discrete_log(Q, G, ord=n, operation='+')

print("[+] K:", K)
print("[+] HEX:", hex(int(K)))
