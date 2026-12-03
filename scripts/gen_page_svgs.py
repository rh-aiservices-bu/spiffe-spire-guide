#!/usr/bin/env python3
"""Draw the Antora page diagrams in the guide's own style.

Deliberately not the excalidraw look: flat rounded boxes, the page's colour tokens, crisp
text, thin arrows. The palette and the SVG rules come from the interactive guide's <style>
via extract_inline_svgs, so there is one place where the colours live.

    python3 -I scripts/gen_page_svgs.py \
        content/modules/ROOT/assets/attachments/spiffe-spire-explained.html \
        content/modules/ROOT/images
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from extract_inline_svgs import light_vars, style_block  # noqa: E402  (same repo, same style)

import re  # noqa: E402

# rough advance widths as a fraction of font-size, measured against the fonts the page asks for
ADV = {"plain": 0.52, "bold": 0.56, "mono": 0.60}


def esc(t):
    return (t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))


def width_of(text, size, kind):
    return len(text) * size * ADV[kind]


class Scene:
    def __init__(self, w, h, label):
        self.w, self.h, self.label = w, h, label
        self.out, self.problems = [], []

    # --- primitives -------------------------------------------------------
    def frame(self, x, y, w, h, label=None, cls="mut"):
        self.out.append(f'<rect class="frame" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>')
        if label:
            self.text(x + 16, y + 22, label, 12.5, cls=f"{cls} mono")

    def text(self, x, y, t, size=13, cls=None, anchor="start", bold=False, mono=False):
        a = f' text-anchor="{anchor}"' if anchor != "start" else ""
        c = f' class="{cls}"' if cls else ""
        b = ' font-weight="700"' if bold else ""
        self.out.append(f'<text x="{x}" y="{y}"{a}{c}{b} font-size="{size}">{esc(t)}</text>')

    def box(self, x, y, w, h, title, sub=(), kind="k8s", size=14.5, sub_size=11.5, dashed=False):
        extra = " dash" if dashed else ""
        self.out.append(
            f'<rect class="box b-{kind}{extra}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')
        lines = [l for l in (sub if isinstance(sub, (list, tuple)) else [sub]) if l]
        cx = x + w / 2
        block = size + 4 + len(lines) * (sub_size + 5)
        ty = y + (h - block) / 2 + size
        self._fit(title, size, "bold", w, title)
        self.text(cx, round(ty, 1), title, size, anchor="middle", bold=True)
        for i, l in enumerate(lines):
            mono = bool(re.search(r"[=:/]|\.(py|json|yaml|crt)\b", l))
            self._fit(l, sub_size, "mono" if mono else "plain", w, title)
            self.text(cx, round(ty + 6 + (i + 1) * (sub_size + 5), 1), l, sub_size,
                      cls="mut mono" if mono else "mut", anchor="middle")

    def note(self, x, y, w, h, lines, kind="k8s", size=12):
        self.out.append(f'<rect class="box b-{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')
        start = y + (h - len(lines) * (size + 6)) / 2 + size
        for i, l in enumerate(lines):
            self._fit(l, size, "plain", w, l)
            self.text(x + w / 2, round(start + i * (size + 6), 1), l, size, cls="mut", anchor="middle")

    def arrow(self, x1, y1, x2, y2, kind=None, dashed=False, both=False, label=None,
              lx=None, ly=None, lsize=11):
        cls = "ar" + (f" {kind}" if kind else "") + (" dash" if dashed else "")
        start = ' marker-start="url(#pah)"' if both else ""
        d = f"M{x1} {y1}" + (f"H{x2}" if y1 == y2 else (f"V{y2}" if x1 == x2 else f"L{x2} {y2}"))
        self.out.append(f'<path class="{cls}" d="{d}" marker-end="url(#pah)"{start}/>')
        if label:
            for i, l in enumerate(label.split("\n")):
                self.text(lx if lx is not None else min(x1, x2) + 8,
                          (ly if ly is not None else min(y1, y2) - 8) + i * (lsize + 3),
                          l, lsize, cls="mut")

    def lifeline(self, x, y1, y2):
        self.out.append(f'<path class="ar dash" d="M{x} {y1}V{y2}" opacity=".55"/>')

    # --- checks -----------------------------------------------------------
    def _fit(self, text, size, kind, box_w, where):
        if width_of(text, size, kind) > box_w - 14:
            self.problems.append(f"{self.label}: {text!r} needs "
                                 f"{width_of(text, size, kind):.0f}px in a {box_w}px box ({where})")

    def audit(self):
        for m in re.finditer(r'<text x="([\d.]+)"[^>]*?font-size="([\d.]+)"[^>]*>(.*?)</text>', "".join(self.out)):
            x, size, t = float(m.group(1)), float(m.group(2)), m.group(3)
            kind = "mono" if "mono" in m.group(0) else ("bold" if "font-weight" in m.group(0) else "plain")
            w = width_of(t, size, kind)
            lo = x - w / 2 if 'text-anchor="middle"' in m.group(0) else x
            if lo < 4 or lo + w > self.w - 4:
                self.problems.append(f"{self.label}: {t!r} runs {lo:.0f}..{lo+w:.0f} outside 0..{self.w}")
        return self.problems

    def render(self, style):
        body = "\n  ".join(self.out)
        return (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            "<!-- GENERATED by scripts/gen_page_svgs.py - do not edit -->\n"
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w} {self.h}" '
            f'width="{self.w}" height="{self.h}" role="img">\n'
            f"<title>{esc(self.label)}</title>\n<style>\n{style}\n</style>\n"
            '<defs><marker id="pah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
            'markerHeight="7" orient="auto-start-reverse">'
            '<path d="M0 0L10 5L0 10z" fill="context-stroke"/></marker></defs>\n'
            f"  {body}\n</svg>\n")


def panel(s, x, y, w, h, kind):
    s.out.append(f'<rect class="box b-{kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')


# ---------------------------------------------------------------- chapter 1
def attestation_sequence():
    s = Scene(1200, 760, "Attestation: the workload sends nothing to prove itself")
    cols = [("Workload (pod)", "os", 120), ("SPIRE Agent (node)", "spire", 360),
            ("kubelet / kernel", "k8s", 600), ("SPIRE Server", "spire", 840),
            ("K8s TokenReview", "k8s", 1080)]
    for name, kind, cx in cols:
        s.box(cx - 105, 30, 210, 56, name, kind=kind, size=13.5)
        s.lifeline(cx, 86, 706)
    W, A, K, S, T = (c[2] for c in cols)

    s.text(34, 122, "NODE ATTESTATION  (once per node)", 12.5, cls="t-spire mono")
    for a, b, lbl, y in [(A, S, "1. here is my projected SA token (PSAT)", 164),
                         (S, T, "2. is this token real?", 212),
                         (T, S, "3. yes: node X, sa spire-agent", 260),
                         (S, A, "4. agent SVID + trust bundle + my entries", 308)]:
        s.arrow(a, y, b, y, kind="spire", label=lbl, lx=min(a, b) + 10, ly=y - 9)

    s.text(34, 364, "WORKLOAD ATTESTATION  (every request)", 12.5, cls="t-os mono")
    for a, b, lbl, y in [(W, A, "5. FetchJWTSVID(aud=keycloak) on the socket", 406),
                         (A, K, "6. who is PID 4242? (SO_PEERCRED)", 454),
                         (K, A, "7. pod hermes-plain, ns user1-hermes, sa hermes-agent", 502)]:
        s.arrow(a, y, b, y, kind="os", label=lbl, lx=min(a, b) + 10, ly=y - 9)
    s.box(A - 160, 528, 420, 62, "8. match selectors against registration entries",
          ["ClusterSPIFFEID"], kind="spire", size=13)
    s.arrow(A, 664, W, 664, kind="os",
            label="9. JWT-SVID  sub=spiffe://.../ns/user1-hermes/sa/hermes-agent",
            lx=W - 100, ly=655)
    s.note(34, 700, 1132, 50,
           ["Why you cannot fake it: the agent asks the KERNEL who is on the socket, and the "
            "KUBELET what that pod is. Nothing the container says is used."], kind="os")
    return s


# ---------------------------------------------------------------- chapter 2
def ztwim_crds():
    s = Scene(1400, 720, "ZTWIM on OpenShift: the CRs you write and what the operator runs")
    s.frame(20, 48, 360, 650, "YOU WRITE  (all name: cluster)")
    crs = [("ZeroTrustWorkloadIdentityManager", "trustDomain, clusterName"),
           ("SpireServer", "jwtIssuer, TTLs, datastore"),
           ("SpireAgent", "k8sPSAT, socketPath"),
           ("SpiffeCSIDriver", "csi.spiffe.io"),
           ("SpireOIDCDiscoveryProvider", "jwtIssuer, managedRoute"),
           ("ClusterSPIFFEID", "which pods get which ID"),
           ("ClusterFederatedTrustDomain", "trust other domains")]
    for i, (n, sub) in enumerate(crs):
        s.box(40, 70 + i * 88, 320, 70, n, [sub], kind="k8s", size=12.5)
    s.box(440, 48, 210, 54, "ZTWIM operator", kind="spire", size=15)
    s.arrow(380, 75, 436, 75, kind="spire", label="reconciles", lx=384, ly=66)

    s.frame(420, 124, 700, 574, "ns: zero-trust-workload-identity-manager", cls="t-spire")
    s.box(450, 168, 300, 96, "StatefulSet spire-server",
          ["spire-server + controller-manager", "PVC (sqlite3)"], kind="spire", size=14)
    s.box(790, 168, 300, 96, "Deployment oidc-discovery",
          ["+ Route oidc-discovery.<apps>"], kind="spire", size=14)
    s.box(450, 322, 300, 74, "DaemonSet spire-agent", ["one per node"], kind="spire", size=14)
    s.box(790, 322, 300, 74, "DaemonSet spiffe-csi-driver", ["mounts the agent socket"],
          kind="spire", size=13.5)
    s.box(450, 452, 300, 74, "ConfigMap spire-bundle", ["CA certs + JWT keys"], kind="spire", size=14)
    s.box(790, 452, 300, 96, "Must match",
          ["agent.socketPath = csi.agentSocketPath", "csi.pluginName = oidc.csiDriverName",
           "server.jwtIssuer = oidc.jwtIssuer"], kind="warn", size=13.5, sub_size=10.5)
    s.arrow(600, 322, 600, 268, kind="spire", both=True)
    s.arrow(752, 359, 786, 359, kind="spire", both=True)
    s.arrow(600, 268, 600, 448, kind="spire", dashed=True)
    s.box(1150, 168, 230, 96, "Your pod", ["volume: csi.spiffe.io", "SPIFFE_ENDPOINT_SOCKET"],
          kind="os", size=14, sub_size=10.5)
    s.box(1150, 400, 230, 96, "Keycloak / Vault / Authorino",
          ["trust the issuer, fetch JWKS"], kind="kc", size=12.5, sub_size=10.5)
    s.arrow(1092, 359, 1216, 268, kind="os", label="socket", lx=1120, ly=300)
    s.arrow(1092, 216, 1146, 430, kind="kc", label="JWKS", lx=1100, ly=330)
    return s


# ---------------------------------------------------------------- chapter 4
def jwt_svid_card():
    s = Scene(1200, 600, "Anatomy of a JWT-SVID")
    panel(s, 30, 34, 1140, 48, "k8s")
    s.text(600, 64, "eyJhbGciOiJSUzI1NiIsImtpZCI6Ii4uLiJ9 . eyJzdWIiOiJzcGlmZmU6Ly8uLi4ifQ . c2lnbmF0dXJl",
           12.5, cls="mut mono", anchor="middle")

    cards = [(30, 300, "gw", "HEADER", ["alg: RS256", "kid: fKhJk0u...", "typ: JWT"],
              ["kid picks the key", "in the JWKS"]),
             (360, 480, "spire", "PAYLOAD",
              ["sub: spiffe://apps.../ns/user1-hermes/sa/hermes-agent",
               "aud: [keycloak realm URL]", "exp: iat + 5m", "iat: 1795600000",
               "iss: https://oidc-discovery...."],
              ["sub = WHO (picked by SPIRE)", "aud = FOR WHOM (picked by the caller)",
               "exp = 5 minutes, then useless"]),
             (870, 300, "kc", "SIGNATURE", ["SPIRE Server", "JWT signing key",
                                            "public half in the JWKS"],
              ["verify through", "/.well-known -> jwks_uri"])]
    for x, w, kind, head, lines, notes in cards:
        panel(s, x, 112, w, 196, kind)
        s.text(x + 16, 138, head, 13, cls=f"t-{kind} mono")
        for i, l in enumerate(lines):
            s._fit(l, 11.5, "mono", w, head)
            s.text(x + 16, 166 + i * 22, l, 11.5, cls="mono")
        s.note(x, 330, w, 30 + len(notes) * 18, notes, kind="k8s", size=11.5)
    s.box(30, 492, 1140, 76, "NOT inside: roles, scopes, username, azp, jti",
          ["A JWT-SVID says WHICH SOFTWARE this is, not what it may do.",
           "Permissions come from Keycloak and the gateway policy."], kind="bad", size=14)
    return s


# ---------------------------------------------------------------- chapter 3
def sandbox_to_mcp():
    s = Scene(1340, 660, "OpenShell sandbox to MCP Gateway, end to end")
    s.frame(20, 48, 500, 560, "SANDBOX POD (OpenShell)", cls="t-os")
    s.box(45, 92, 210, 88, "Agent (Hermie)", ["sees only a placeholder"], kind="os", size=14)
    s.box(285, 92, 210, 88, "OpenShell supervisor", ["egress proxy: swaps it", "for the real token"],
          kind="os", size=13.5, sub_size=10.5)
    s.box(45, 256, 210, 72, "SPIRE Agent (node)", kind="spire", size=13.5)
    s.box(285, 256, 210, 72, "Workload API socket", ["mounted by the CSI driver"], kind="spire",
          size=13.5, sub_size=10.5)
    s.arrow(390, 256, 390, 184, kind="spire", label="1. FetchJWTSVID", lx=396, ly=225)
    s.arrow(257, 292, 283, 292, kind="spire", both=True)
    s.note(45, 400, 450, 92,
           ["The sandbox never holds the JWT-SVID, the Keycloak token,",
            "or any secret. It only ever sees an opaque placeholder,",
            "the same trick as --provider maas in module 2."], kind="os")

    s.box(580, 92, 240, 88, "OpenShell Gateway", ["SPIFFE broker, has its own SVID"],
          kind="os", size=14, sub_size=10.5)
    s.arrow(522, 120, 576, 120, kind="os", label="2. SVID + grant request", lx=526, ly=111)
    s.box(880, 92, 280, 104, "Keycloak (realm)",
          ["token endpoint, RFC 8693", "client auth = jwt-spiffe"], kind="kc", size=15, sub_size=10.5)
    s.arrow(822, 118, 876, 118, kind="kc", label="3. token exchange", lx=826, ly=109)
    s.arrow(876, 170, 822, 170, kind="kc", label="4. sub=bob  azp=sandbox", lx=826, ly=186)
    s.box(880, 280, 280, 72, "SPIRE OIDC provider", ["publishes the JWKS"], kind="spire",
          size=14, sub_size=10.5)
    s.arrow(1020, 280, 1020, 200, kind="spire", label="verifies the SVID", lx=1026, ly=250)
    s.arrow(576, 160, 522, 160, kind="os", label="5. token, to the supervisor only", lx=526, ly=151)
    s.box(580, 420, 280, 104, "MCP Gateway",
          ["1. JWT from the realm", "2. tool:X in roles", "3. azp = agent (new CEL)"],
          kind="gw", size=15, sub_size=10.5)
    s.arrow(430, 404, 600, 416, kind="gw", label="6. tools/call + Bearer", lx=330, ly=390)
    s.box(880, 440, 280, 72, "MCP servers, then plant-api", kind="k8s", size=13.5)
    s.arrow(862, 476, 876, 476, kind="gw", label="7. allowed", lx=790, ly=466)
    s.arrow(1020, 352, 960, 436, kind="kc", dashed=True, label="JWKS (realm)", lx=1030, ly=400)
    return s


# ---------------------------------------------------------------- chapter 6
def lab_today_vs_target():
    s = Scene(1400, 660, "Our lab: today versus the target")
    s.frame(20, 40, 620, 600, "TODAY  (main branch)")
    for y, h, kind, title, sub in [
        (84, 80, "bad", "mcp-token-refresh.py in the sandbox",
         ["grant_type=password as realm user 'bob'", "MCP_USERNAME / MCP_PASSWORD env vars"]),
        (196, 74, "kc", "Keycloak public client mcp-gateway",
         ["azp=mcp-gateway, no sub, no aud, 18 tool roles"]),
        (296, 58, "os", "gateway.json, which Hermie reads", []),
        (382, 84, "gw", "MCP Gateway AuthPolicy",
         ["mcp: jwt issuerUrl realm | mcps: tool:X in roles", "asks: does bob hold tool:X? no agent in it"]),
        (502, 72, "bad", "OpenShell chart 0.0.92 / CLI 0.1",
         ["static credentials only, no token_grant"]),
    ]:
        s.box(50, y, 560, h, title, sub, kind=kind, size=13.5, sub_size=10.5)
    for y1, y2 in [(164, 192), (270, 292), (354, 378)]:
        s.arrow(330, y1, 330, y2, kind=None)

    s.frame(680, 40, 700, 600, "TARGET", cls="t-os")
    s.box(705, 84, 320, 80, "ZTWIM installed", ["v1.1.3, ClusterSPIFFEID per tenant"],
          kind="spire", size=14, sub_size=10.5)
    s.box(1050, 84, 310, 80, "Path A: hermes-plain", ["broker sidecar + csi.spiffe.io"],
          kind="os", size=14, sub_size=10.5)
    s.box(705, 196, 655, 80, "Broker: password grant, then RFC 8693 exchange",
          ["client auth = JWT-SVID or X509-SVID", "result: sub=bob, azp=hermes-agent"],
          kind="kc", size=14, sub_size=10.5)
    s.box(705, 308, 655, 86, "AuthPolicy adds one CEL predicate",
          ["has(auth.identity.azp) && auth.identity.azp == 'hermes-agent'",
           "user-only token -> 403, exchanged token + role -> allow"],
          kind="gw", size=14, sub_size=10.5)
    s.box(705, 426, 655, 62, "jti joins Authorino, plant-api audit and MLflow",
          kind="spire", size=13.5)
    s.box(705, 520, 655, 62, "Path B: sandbox via OpenShell token_grant",
          ["needs 0.0.92 -> v0.0.113 or newer"], kind="bad", size=13.5, sub_size=10.5,
          dashed=True)
    for y1, y2 in [(164, 192), (276, 304), (394, 422)]:
        s.arrow(1032, y1, 1032, y2, kind="os")
    return s


FIGURES = [("attestation-sequence.svg", attestation_sequence),
           ("ztwim-crds.svg", ztwim_crds),
           ("jwt-svid-card.svg", jwt_svid_card),
           ("sandbox-to-mcp.svg", sandbox_to_mcp),
           ("lab-today-vs-target.svg", lab_today_vs_target)]


def main(src, outdir):
    css = re.search(r"<style>(.*?)</style>", Path(src).read_text(encoding="utf-8"), re.S).group(1)
    style, _ = style_block(css, light_vars(css))
    Path(outdir).mkdir(parents=True, exist_ok=True)
    bad = []
    for name, fn in FIGURES:
        scene = fn()
        bad += scene.audit()
        dst = Path(outdir) / name
        dst.write_text(scene.render(style), encoding="utf-8")
        print(f"wrote {dst} ({dst.stat().st_size} bytes, {scene.w}x{scene.h})")
    if bad:
        print("\nLAYOUT PROBLEMS:")
        for b in bad:
            print("  -", b)
        sys.exit(1)
    print("\nlayout clean: every label fits its box and the canvas")


if __name__ == "__main__":
    main(*sys.argv[1:3])
