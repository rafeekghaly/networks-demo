"""
Demo 2 — DNS vs ENS Latency Measurement
Cairo University — Computer Networks Spring 2026
Blockchain in Networking: Decentralized DNS, Routing & Trust

Original Research — run live during presentation.
Press START in the window to begin.
Logs print in this terminal in real time.

Requirements: pip install matplotlib dnspython requests numpy
"""

import dns.resolver
import time
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from matplotlib.widgets import Button
import numpy as np
import threading
import requests

# ─── CONFIG ────────────────────────────────────────────
DNS_DOMAIN   = "google.com"
ENS_NAME     = "vitalik.eth"
N_QUERIES    = 1000
DNS_SERVER   = "8.8.8.8"
ETH_RPC      = "https://cloudflare-eth.com"
ENS_REGISTRY = "0x00000000000C2E074eC69A0dFb2997BA6C7d2e1e"
VITALIK_NODE = "0xee6c4522aab0003e8d14cd40a6af439055fd2577cbe763a7071d6ec1d27e0571"

dns_times = []
ens_times = []
lock      = threading.Lock()
started   = False

# ─── DNS QUERY ─────────────────────────────────────────
def query_dns():
    resolver = dns.resolver.Resolver()
    resolver.nameservers = [DNS_SERVER]
    resolver.timeout = 3
    resolver.lifetime = 3
    start = time.perf_counter()
    try:
        answer = resolver.resolve(DNS_DOMAIN, 'A')
        elapsed = (time.perf_counter() - start) * 1000
        ip = str(answer[0])
        return round(elapsed, 2), ip
    except Exception as ex:
        return None, str(ex)[:50]

# ─── ENS QUERY ─────────────────────────────────────────
def query_ens():
    payload = {
        "jsonrpc": "2.0",
        "method":  "eth_call",
        "params":  [{"to": ENS_REGISTRY,
                     "data": "0x0178b8bf" + VITALIK_NODE[2:].zfill(64)},
                    "latest"],
        "id": 1
    }
    start = time.perf_counter()
    try:
        resp = requests.post(ETH_RPC, json=payload, timeout=5)
        elapsed = (time.perf_counter() - start) * 1000
        if resp.status_code == 200:
            result = resp.json().get("result", "")
            addr   = "0x" + result[-40:] if len(result) >= 40 else "—"
            return round(elapsed, 2), addr
        return None, f"HTTP {resp.status_code}"
    except Exception as ex:
        return None, str(ex)[:50]

# ─── COLLECTION THREADS ────────────────────────────────
def collect_dns():
    for i in range(N_QUERIES):
        print(f"  DNS #{i+1:02d} → asking {DNS_SERVER} for {DNS_DOMAIN} ...")
        t, detail = query_dns()
        if t:
            with lock:
                dns_times.append(t)
            print(f"  DNS #{i+1:02d} ✓  {t:.0f}ms  →  {DNS_DOMAIN} = {detail}")
            print(f"           path: stub resolver → {DNS_SERVER} → root → .com → authoritative NS")
        else:
            print(f"  DNS #{i+1:02d} ✗  failed — {detail}")
        time.sleep(0.05)

def collect_ens():
    for i in range(N_QUERIES):
        print(f"  ENS #{i+1:02d} → eth_call on ENS Registry contract (vitalik.eth) ...")
        t, detail = query_ens()
        if t:
            with lock:
                ens_times.append(t)
            print(f"  ENS #{i+1:02d} ✓  {t:.0f}ms  →  resolver contract = {detail}")
            print(f"           path: browser → Infura/RPC → Ethereum node → ENS smart contract")
        else:
            print(f"  ENS #{i+1:02d} ✗  failed — {detail}")
        time.sleep(0.15)

# ─── START BUTTON CALLBACK ─────────────────────────────
def on_start(event):
    global started
    if started:
        return
    started = True
    btn.label.set_text("● MEASURING...")
    btn.label.set_color("#f5a623")
    btn.ax.set_facecolor("#1a1400")
    fig.canvas.draw_idle()
    print("\n" + "─"*60)
    print(f"  Started — {N_QUERIES} DNS queries + {N_QUERIES} ENS queries")
    print(f"  DNS:  {DNS_DOMAIN} via {DNS_SERVER} (UDP)")
    print(f"  ENS:  {ENS_NAME} via Ethereum JSON-RPC")
    print("─"*60 + "\n")
    t1 = threading.Thread(target=collect_dns, daemon=True)
    t2 = threading.Thread(target=collect_ens, daemon=True)
    t1.start()
    t2.start()

# ─── FIGURE — identical to original ───────────────────
fig = plt.figure(figsize=(14, 7))
fig.patch.set_facecolor('#0a0c10')
fig.suptitle(
    'Demo 2 — DNS vs ENS Latency  |  Original Research  |  Cairo University CNS 2026',
    color='#e2e4ed', fontsize=13, fontweight='bold', y=0.98
)

ax1 = fig.add_subplot(1, 2, 1)
ax2 = fig.add_subplot(1, 2, 2)

for ax in [ax1, ax2]:
    ax.set_facecolor('#12151c')
    ax.tick_params(colors='#6b7080')
    ax.spines['bottom'].set_color('#2a2d38')
    ax.spines['top'].set_color('#2a2d38')
    ax.spines['left'].set_color('#2a2d38')
    ax.spines['right'].set_color('#2a2d38')

# ─── START BUTTON ──────────────────────────────────────
ax_btn = fig.add_axes([0.42, 0.01, 0.16, 0.055])
btn = Button(ax_btn, '▶  START',
             color='#0a1a0a', hovercolor='#0d2a0d')
btn.label.set_color('#3ecf8e')
btn.label.set_fontsize(13)
btn.label.set_fontweight('bold')
btn.label.set_fontfamily('monospace')
btn.on_clicked(on_start)

# ─── ANIMATION — identical to original ────────────────
def animate(frame):
    with lock:
        d = list(dns_times)
        e = list(ens_times)

    ax1.clear()
    ax2.clear()

    for ax in [ax1, ax2]:
        ax.set_facecolor('#12151c')
        ax.tick_params(colors='#6b7080')
        for spine in ax.spines.values():
            spine.set_color('#2a2d38')

    # LEFT: live scatter
    ax1.set_title(f'Live measurements  ({len(d)} DNS, {len(e)} ENS)',
                  color='#e2e4ed', fontsize=11, pad=10)
    ax1.set_xlabel('Query number', color='#6b7080', fontsize=10)
    ax1.set_ylabel('Latency (ms)', color='#6b7080', fontsize=10)

    if d:
        ax1.scatter(range(len(d)), d, color='#4a9eff', s=25, alpha=0.8,
                    label=f'DNS (google.com) — avg {np.mean(d):.0f}ms', zorder=3)
        ax1.axhline(np.mean(d), color='#4a9eff', linewidth=1,
                    linestyle='--', alpha=0.5)
    if e:
        ax1.scatter(range(len(e)), e, color='#3ecf8e', s=25, alpha=0.8,
                    label=f'ENS (vitalik.eth) — avg {np.mean(e):.0f}ms', zorder=3)
        ax1.axhline(np.mean(e), color='#3ecf8e', linewidth=1,
                    linestyle='--', alpha=0.5)
    if d or e:
        ax1.legend(facecolor='#1a1e28', edgecolor='#2a2d38',
                   labelcolor='#e2e4ed', fontsize=9)

    ax1.grid(color='#1a1e28', linewidth=0.5)
    ax1.set_xlim(-1, N_QUERIES + 1)

    if not started:
        ax1.text(0.5, 0.5, 'Press  ▶ START  to begin',
                 transform=ax1.transAxes, ha='center', va='center',
                 color='#6b7080', fontsize=13, fontfamily='monospace')

    # RIGHT: histogram
    ax2.set_title('Latency distribution', color='#e2e4ed', fontsize=11, pad=10)
    ax2.set_xlabel('Latency (ms)', color='#6b7080', fontsize=10)
    ax2.set_ylabel('Frequency', color='#6b7080', fontsize=10)

    if len(d) > 3:
        ax2.hist(d, bins=15, color='#4a9eff', alpha=0.7,
                 label=f'DNS  avg={np.mean(d):.0f}ms  p95={np.percentile(d,95):.0f}ms',
                 edgecolor='#0a0c10', linewidth=0.5)
    if len(e) > 3:
        ax2.hist(e, bins=15, color='#3ecf8e', alpha=0.7,
                 label=f'ENS  avg={np.mean(e):.0f}ms  p95={np.percentile(e,95):.0f}ms',
                 edgecolor='#0a0c10', linewidth=0.5)
    if len(d) > 3 or len(e) > 3:
        ax2.legend(facecolor='#1a1e28', edgecolor='#2a2d38',
                   labelcolor='#e2e4ed', fontsize=9)

    ax2.grid(color='#1a1e28', linewidth=0.5, axis='y')

    if not started:
        ax2.text(0.5, 0.5, 'Waiting...',
                 transform=ax2.transAxes, ha='center', va='center',
                 color='#6b7080', fontsize=13, fontfamily='monospace')

    # summary box
    if len(d) > 5 and len(e) > 5:
        ratio = np.mean(e) / np.mean(d)
        summary = (
            f"DNS (8.8.8.8 → google.com)\n"
            f"  avg: {np.mean(d):.0f}ms   min: {min(d):.0f}ms   max: {max(d):.0f}ms\n\n"
            f"ENS (Ethereum → vitalik.eth)\n"
            f"  avg: {np.mean(e):.0f}ms   min: {min(e):.0f}ms   max: {max(e):.0f}ms\n\n"
            f"ENS is {ratio:.0f}x slower than DNS\n"
            f"Paper (Table 7): ENS block time ~12s, ~18.5 TPS\n"
            f"Source: Jeon & Park, Applied Sciences 2026"
        )
        fig.text(0.5, 0.02, summary, ha='center', va='bottom',
                 color='#6b7080', fontsize=8.5, fontfamily='monospace',
                 bbox=dict(boxstyle='round,pad=0.5', facecolor='#12151c',
                           edgecolor='#2a2d38', alpha=0.9))

    fig.text(0.02, 0.5,
             f'DNS: {len(d)}/{N_QUERIES}\nENS: {len(e)}/{N_QUERIES}',
             color='#6b7080', fontsize=9, va='center',
             fontfamily='monospace')

    plt.tight_layout(rect=[0.04, 0.10, 1, 0.95])

if __name__ == "__main__":
    print("\n" + "="*60)
    print("  DEMO 2 — DNS vs ENS Latency Measurement")
    print("  Cairo University — Computer Networks 2026")
    print("="*60)
    print(f"\n  Window opening — press the green START button.")
    print(f"  Logs will print here in real time as queries run.")
    print("="*60 + "\n")

    ani = animation.FuncAnimation(
        fig, animate, interval=500, cache_frame_data=False
    )
    plt.show()

    print("\n" + "="*60)
    print("  FINAL RESULTS")
    print("="*60)
    if dns_times:
        print(f"\n  DNS  — {len(dns_times)} samples")
        print(f"    avg: {np.mean(dns_times):.1f}ms")
        print(f"    min: {min(dns_times):.1f}ms")
        print(f"    max: {max(dns_times):.1f}ms")
        print(f"    p95: {np.percentile(dns_times,95):.1f}ms")
    if ens_times:
        print(f"\n  ENS  — {len(ens_times)} samples")
        print(f"    avg: {np.mean(ens_times):.1f}ms")
        print(f"    min: {min(ens_times):.1f}ms")
        print(f"    max: {max(ens_times):.1f}ms")
        print(f"    p95: {np.percentile(ens_times,95):.1f}ms")
    if dns_times and ens_times:
        ratio = np.mean(ens_times) / np.mean(dns_times)
        print(f"\n  ENS is {ratio:.0f}x slower than DNS on average")
        print(f"\n  Cite as original research — your own measurements")
        print(f"  Paper: Jeon & Park, Applied Sciences 2026, Table 7")
    print("\n" + "="*60 + "\n")