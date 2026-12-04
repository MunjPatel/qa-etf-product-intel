# Interview Preparation: ETF Product Strategy
## BlackRock iShares / WisdomTree Quantitative Analyst

---

## 1. ETF Product Development Fundamentals

### Q: Walk me through how you would assess whether WisdomTree should launch a new ETF in a given market segment.

**A:** I'd approach it as a five-stage framework:

1. **Market sizing** — Estimate total addressable market (TAM) using existing ETF AUM in the category, inflows/outflows (Morningstar/Bloomberg), and institutional demand signals. A category with <$2B total AUM rarely justifies the fixed cost of a launch.

2. **Competitive mapping** — Assess issuer HHI concentration. If BlackRock + Vanguard hold >80% share and compete on sub-5bps fees, margin destruction is severe. I look for fragmented markets (HHI < 0.35) or oligopolies with structural gaps.

3. **WisdomTree edge** — WisdomTree's core moat is fundamental/dividend-weighting. I score how well this methodology translates to the target category. Intl Developed Dividend = 95/100; US Large-Cap Core = 10/100.

4. **Cannibalization audit** — Would the new product pull AUM from existing WT products (DLN, DGRW, DEM)? I compute intra-WT category overlap to flag risk.

5. **Operational feasibility** — Index licensing cost (custom index vs replication), creation/redemption AP agreements, SEC exemptive relief timeline (~12 months), seed capital ($25M minimum), target TER to be competitive.

**Decision framework:** LAUNCH if composite gap score ≥ 65; PARTNER (white-label/sub-advisory) if 45–65; PASS if < 45.

---

### Q: What is the Herfindahl-Hirschman Index and how do you use it in ETF product analysis?

**A:** HHI = Σ(market share_i²) across issuers in a category. 

- **HHI < 0.15** → highly competitive / fragmented (thematic, ESG niche)
- **HHI 0.15–0.40** → moderate concentration (most EM, factor ETFs)
- **HHI > 0.40** → concentrated / oligopoly (US core equity — BlackRock + Vanguard)

In ETF product analysis I use it as a **proxy for entry difficulty**. A high HHI category like US Large-Cap Core (HHI ≈ 0.75) means two incumbents control the shelf — almost impossible to gain distribution without meaningfully lower fees. A low-HHI thematic category with fragmented small issuers is easier to displace.

I also use **intra-category return correlation** (ρ_avg) as a secondary crowding metric — high correlation means products are undifferentiated.

---

### Q: How does ETF creation/redemption arbitrage keep NAV tracking error tight?

**A:** The in-kind creation/redemption mechanism is key:

- **If ETF trades at premium (Price > NAV):** Authorised Participants (APs) buy the basket of underlying securities, deliver them to the fund, and receive new ETF shares in return. They sell those shares into the market, pushing the price back to NAV.
- **If ETF trades at discount (Price < NAV):** APs buy ETF shares cheaply, redeem for the underlying basket, and sell individual securities at fair value.

This arbitrage is essentially risk-free for APs (bounded by transaction costs) so it converges quickly. The tracking error that remains is from: (1) cash drag, (2) bid-ask spreads on illiquid underlying securities, (3) FX hedging costs (international ETFs), (4) securities lending revenue (which can make tracking error *negative*).

For product development, tight tracking error is a sellable feature. iShares advertises single-digit bps tracking difference on IVV vs S&P 500.

---

### Q: What is the difference between tracking difference and tracking error?

**A:**
- **Tracking error** = annualised standard deviation of daily return difference between ETF and benchmark. Measures *consistency* of tracking.
- **Tracking difference** = cumulative return of ETF minus cumulative return of benchmark over a period (e.g., 1 year). Measures *cost of holding*. Negative TD means the ETF outperformed (net of fees) — driven by securities lending revenue, optimized sampling, or dividend timing.

For product strategy: tracking difference matters more for cost-sensitive advisors (the AUM-weighted average of TD over 3 years is a marketing weapon). Tracking error matters more for institutions that mark-to-market daily.

---

## 2. Quantitative Techniques

### Q: How would you construct a liquidity score for a universe of ETFs?

**A:** I use a composite of:

1. **Avg Daily Dollar Volume (ADV)** — primary signal. `ADV = mean(Close_t × Volume_t)` over trailing 90 days. ADV > $100M = highly liquid.

2. **Bid-ask spread proxy** — if tick data unavailable, use 30-day rolling `(High - Low) / Close` as proxy.

3. **Underlying basket liquidity** — especially important for fixed income ETFs. If the underlying bonds trade by appointment, the ETF will gap at stress. I use weighted average CDS spread or Markit bond liquidity scores.

4. **Amihud Illiquidity Ratio** — `|R_t| / DollarVolume_t` daily, then average. Higher = less liquid. Useful to compare small vs large ETFs on a scale-normalized basis.

For the project I used `ADV ($M)` as the primary proxy since only OHLCV data was available.

---

### Q: Walk me through the Sharpe ratio calculation for an ETF and its limitations.

**A:** 
```
Sharpe = (R_ann - R_f) / σ_ann
```
where `R_ann` = CAGR over the period, `R_f` = risk-free rate (5.25% 2026 proxy), `σ_ann = σ_daily × √252`.

**Limitations for ETFs:**
1. **Non-normality** — Equity ETFs have fat tails and negative skew. Sharpe underweights tail risk. Better: Sortino (downside deviation only), Calmar (return / max drawdown).
2. **Look-ahead bias** — Sharpe computed on historical data; factor tilts (momentum, quality) often exhibit Sharpe decay post-discovery.
3. **Risk-free rate sensitivity** — In a 2022 rate environment, most equity ETFs had negative Sharpe. Single number is period-dependent.
4. **Short history** — New ETFs with 1–2 year track records have unreliable Sharpe estimates (SE = σ/√T).
5. **Beta ignored** — A 2× leveraged ETF will show high Sharpe in a bull market but isn't a "good" risk-adjusted investment by any structural metric.

For product screening I use Sharpe as a 1st-pass filter but always cross-check with max drawdown and rolling 12-month Sharpe distributions.

---

### Q: How would you measure overlap between two ETFs?

**A:** Three levels of overlap:

1. **Return correlation** — `ρ(r_A, r_B)` over trailing 1 year. ρ > 0.90 implies functional substitutability. Fast to compute, no holdings data needed.

2. **Holdings overlap** — `Jaccard(A, B)` = |A ∩ B| / |A ∪ B|. Or weighted overlap: `Σ min(w_i^A, w_i^B)`. Requires daily holdings files.

3. **Factor exposure** — Run both ETFs through a Barra-style factor model. If both load heavily on the same risk factors (e.g., value + low volatility), they're substitutes even with different holdings.

For this project I used return correlation as the primary measure (data-available without holdings files). The correlation heatmap shows that within-category ETFs typically have ρ > 0.90, confirming they're substitutes.

---

## 3. Product Strategy & Competitive Intelligence

### Q: Why is WisdomTree's dividend-weighting methodology superior to market-cap weighting in certain markets?

**A:** Market-cap weighting creates a **momentum feedback loop** — you buy more of what has gone up. This embeds a growth premium that can be expensive.

WisdomTree's **dividend-weighted index** rebalances annually to overweight stocks with high absolute dividend payments, effectively imposing a **value tilt** without pure price-to-book screens. The key advantages:

1. **Automatic de-risking** — After a bubble, overpriced stocks cut dividends, automatically reducing their weight. Avoids the TMT bubble overconcentration problem.
2. **Income yield enhancement** — 50–100bps higher dividend yield than cap-weight equivalent, meaningful for income-oriented institutional buyers.
3. **Rebalancing alpha** — Annual rebalancing to dividend weights harvests mean-reversion in relative stock valuations.
4. **EM advantage** — EM markets have more state-owned enterprises with high mandated dividends and thin minority shareholder protections. Dividend-weighting screens out low-dividend growth traps (e.g., China SOEs).

**Where it doesn't work:** US Large-Cap Core — the S&P 500 is already a quality screen, dividend yield spread is narrow, and fee competition is brutal. No structural advantage to justify a higher TER.

---

### Q: How would you price (set a TER for) a new WisdomTree ETF entering the Intl Developed Dividend space?

**A:** Pricing analysis:

| Competitor | Ticker | TER  | AUM ($B) |
|------------|--------|------|----------|
| iShares    | IDV    | 0.49%| 4        |
| WisdomTree | (new)  | ?    | target   |
| DFA        | DFAI   | 0.11%| large    |

Framework:
1. **Cost floor** — Index licensing + fund operating costs ≈ 0.08–0.15% for a simple international dividend index.
2. **Value premium** — Custom WisdomTree dividend-weighted index vs plain MSCI EAFE = 0.10–0.20% premium warranted if we can show historical outperformance.
3. **Competitive ceiling** — IDV at 0.49% is the natural benchmark. We should undercut to take share.
4. **Target TER: 0.28–0.35%** — Positions us at ~0.15% discount to IDV, well above zero-cost passive ETFs (EFA at 0.07%), with room for a sustainable operating margin.

Distribution: anchor at 0.35% with fee waiver to 0.28% for first 2 years as an AUM accumulation incentive.

---

### Q: What is cannibalization risk and how do you quantify it for a new ETF launch?

**A:** Cannibalization risk = the probability that inflows to the new product come predominantly from existing WisdomTree products rather than external competitors.

**Quantification:**

1. **AUM overlap measure** = WT's current AUM in the target category / total category AUM. If WT has 15% category share, up to 15% of new flows could cannibalize.

2. **Return correlation with existing WT products** — If the new Intl Developed Dividend ETF has ρ > 0.85 with DGRW, advisors may swap one for the other.

3. **Investor base overlap** — If DGRW buyers are income-focused US advisors, they're the same audience for the new Intl Div product. Survey / channel analysis required.

4. **Scenario modeling:**
   - **Bear case:** 60% of inflows from DLN/DGRW. Net new AUM = 40%.
   - **Base case:** 25% internal, 75% external (new clients, BlackRock switchers).
   - **Bull case:** <15% internal (AUM inflection among RIAs who currently have zero WisdomTree exposure).

For the Intl Div category: WisdomTree (DEM, EPI) has ~$3.5B vs category total ~$8B. Cannibalization risk = **MEDIUM** but primarily from EM-focused products, not developed market. Net opportunity is high.

---

## 4. Behavioural / Fit Questions

### Q: Why BlackRock iShares?

**A:** iShares is the product strategy group I most want to learn from — it manages $3.5T in AUM across 1,400+ funds and operates the full product lifecycle from index design through AP management, regulatory filing, and investor distribution. Specifically the "Client and Product" function sits at the intersection of client intelligence and commercial strategy — it's where quantitative rigor directly translates to business decisions. I want to work where my factor analysis and competitive scoring models drive real launch/kill decisions, not just research reports.

### Q: Why WisdomTree?

**A:** WisdomTree occupies a rare position — large enough to have institutional credibility ($80B AUM) but small enough that individual analyst contributions drive product strategy. The fundamental-indexing methodology is intellectually differentiated from pure passive, and the EM dividend franchise (EPI, DEM) is a competitive moat that's genuinely hard to replicate. I want to be part of defending and extending that moat.

---

## 5. Technical Edge Cases

### Q: How does a fixed income ETF maintain a tight NAV during a credit stress event?

**A:** This is the key structural challenge for products like HYG, LQD. During March 2020:

- HYG traded at a 5% discount to NAV intraday — bond market effectively closed but ETF continued to trade.
- **This is a feature, not a bug** — the ETF provided *price discovery* for the underlying bond market when OTC trading froze.

Mechanically: (1) APs can redeem in-kind but face large bid-ask spreads in the bond market. (2) The "fair value" NAV is estimated by independent pricing vendors using matrix pricing — which can lag actual tradeable prices. (3) The apparent discount often reflects NAV stale pricing, not genuine liquidity impairment.

Product implication: When designing a credit ETF, choose underlyings with active secondary market (Bloomberg eligible bonds, >$750M issue size, <5 year duration) to minimize AP friction. Avoid pre-crisis bonds with complex call structures.

---

*Last updated: December 2026 | For BlackRock iShares & WisdomTree Applications*
