# DNS vs ENS Latency Measurement

**Original research conducted for Cairo University — Computer Networks Spring 2026**
**Topic: Blockchain in Networking — Decentralized DNS, Blockchain-Based Routing & Trust Implications**

---

## What This Is

This repository contains a live measurement tool that compares the latency of traditional DNS resolution against Ethereum Name Service (ENS) blockchain-based DNS resolution. Queries are run simultaneously against both systems, with results plotted in real time.

This is original empirical research supporting the argument made in:

> Jeon, J. & Park, S. (2026). *A Survey on Traditional DNS and Blockchain-Based DNS: Comparative Analysis, Challenges, and Future Directions*. Applied Sciences, 16(2), 598. https://doi.org/10.3390/app16020598

The paper states (Table 7) that ENS has a block generation time of ~12 seconds and ~18.5 TPS. Our measurements validate and quantify the practical latency implications of this for end users.

---

## Key Findings

From 1,000 DNS queries and 1,000 ENS queries collected live:

| Metric | DNS (google.com via 8.8.8.8) | ENS (vitalik.eth via Ethereum) |
|--------|------------------------------|-------------------------------|
| Average latency | **47ms** | **501ms** |
| Minimum | 40ms | 366ms |
| Maximum | 134ms | 2,041ms |
| p95 | 62ms | 556ms |
| Sample size | 1,000 | 1,000 |

**ENS is ~11x slower than traditional DNS on average.**

The DNS distribution is tight and predictable (40–134ms). The ENS distribution is wider and higher (366–2,041ms) reflecting the overhead of querying an Ethereum node via RPC, waiting for blockchain state, and receiving the resolver contract response.

![Results — 1000 DNS vs 1000 ENS queries](results_screenshot.png)

---

## Why This Matters

Traditional DNS resolves a domain name in ~47ms by querying a centralized resolver hierarchy (stub → recursive → root → TLD → authoritative). The answer is cached and returned quickly.

ENS resolves a `.eth` domain by:
1. Sending an `eth_call` to an Ethereum RPC endpoint (Infura, Cloudflare-eth, etc.)
2. The RPC endpoint queries an Ethereum full node
3. The node calls the ENS Registry smart contract on-chain
4. The contract returns the resolver address
5. A second call retrieves the actual record (IP, IPFS hash, wallet address)

Each step adds latency. The RPC round trip alone accounts for most of the ~500ms overhead.

This latency is a deployment barrier for BDNS. Traditional DNS handles billions of queries per day with sub-100ms response times. Current ENS infrastructure cannot match this at scale.

However — DNS achieves its speed by trusting three organizations you have no relationship with: your ISP's resolver, ICANN's root servers, and Verisign's .com registry. Any of these can censor, redirect, or log your queries. ENS achieves its slower response by trusting no single authority — the record is immutable on a blockchain that nobody controls.

This is the fundamental tradeoff this research quantifies empirically.

---

## How to Run

### Requirements

```bash
pip install dnspython matplotlib numpy requests
```

### Run

```bash
python demo2_latency.py
```

A window opens. Press the green **▶ START** button to begin collection. The graph updates live as queries complete. Logs print in the terminal showing each query, who replied, and the full resolution path.

Close the window when done — final statistics print in the terminal.

### Configuration

Edit these values at the top of `demo2_latency.py`:

```python
DNS_DOMAIN = "google.com"    # domain to query via DNS
ENS_NAME   = "vitalik.eth"   # ENS name to resolve
N_QUERIES  = 50              # number of queries each (set to 1000 for full research)
DNS_SERVER = "8.8.8.8"       # DNS resolver to use
ETH_RPC    = "https://cloudflare-eth.com"  # Ethereum RPC endpoint
```

---

## What the Output Looks Like

**Terminal logs (live):**
```
  DNS #01 → asking 8.8.8.8 for google.com ...
  DNS #01 ✓  18ms  →  google.com = 142.250.185.46
           path: stub resolver → 8.8.8.8 → root → .com registry → authoritative NS

  ENS #01 → eth_call on ENS Registry contract (vitalik.eth) ...
  ENS #01 ✓  634ms  →  resolver contract = 0x4976fb3...
           path: browser → Infura/RPC → Ethereum node → ENS smart contract
```

**Window:** Two panels — left shows live scatter plot of every query as it completes, right shows the latency distribution histogram building in real time. Summary statistics appear at the bottom once enough data is collected.

---

## How ENS Resolution Works

For context — when this script queries `vitalik.eth`, this is what happens on the blockchain side:

1. The ENS name is normalized and converted to a 32-byte namehash
2. An `eth_call` is sent to the ENS Registry contract at `0x00000000000C2E074eC69A0dFb2997BA6C7d2e1e`
3. The Registry returns the address of the Resolver contract for that name
4. A second call to the Resolver returns the actual record (IPFS hash, IP address, or wallet address)
5. The response travels back through the RPC endpoint to the client

Unlike traditional DNS where you trust ICANN → Verisign → your ISP, ENS trusts a smart contract running on Ethereum. The record cannot be altered without the owner's private key. No registrar can seize it. No government can order it deleted.

The cost is latency and a dependency on RPC infrastructure (Infura, Cloudflare-eth) — which re-introduces a degree of centralization at the access layer even though the underlying ledger is decentralized. This is the core finding of Jeon & Park (2026) §6.3.

---

## Repository Structure

```
.
├── demo2_latency.py       # main measurement script
├── results_screenshot.png # 1000-sample results (DNS avg 47ms, ENS avg 501ms)
└── README.md              # this file
```

---

## Academic Context

This measurement directly validates claims in the primary survey paper:

| Paper claim | Our measurement |
|-------------|-----------------|
| ENS block generation ~12s | Consistent with observed ~500ms avg (multiple confirmations needed) |
| Ethereum ~18.5 TPS | Consistent with ENS latency spread and occasional spikes to 2,000ms under load |
| DNS sub-100ms typical | Confirmed: avg 47ms, p95 62ms across 1,000 queries |

**Primary source:**
Jeon, J. & Park, S. (2026). A Survey on Traditional DNS and Blockchain-Based DNS: Comparative Analysis, Challenges, and Future Directions. *Applied Sciences*, 16(2), 598. https://doi.org/10.3390/app16020598

**Supporting source:**
Mastilak, L., Helebrandt, P., Galinski, M. & Kotuliak, I. (2022). Secure Inter-Domain Routing Based on Blockchain: A Comprehensive Survey. *Sensors*, 22(4), 1437. https://doi.org/10.3390/s22041437

---

## Notes on Methodology

- DNS queries use native UDP via `dnspython` to `8.8.8.8` — this is how your OS resolves domains normally
- ENS queries use `eth_call` JSON-RPC to the ENS Registry contract — this is how browsers with ENS support resolve `.eth` names
- Both query types run concurrently in separate threads
- Results include all successful responses — failed queries (timeouts) are logged but excluded from statistics
- Measurements taken from Cairo, Egypt — latency will vary by geographic location and network conditions
- ENS results reflect the full round-trip to an Ethereum RPC endpoint, not just blockchain state lookup time

---

*Cairo University — Faculty of Engineering — Computer Networks Spring 2026*
