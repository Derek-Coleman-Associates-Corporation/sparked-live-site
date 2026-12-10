# Sparked Live Site Backlog

## [PLANNED] Multi-Region Creator Application Routing on `/creators/` (UK, Mexico, Brazil & Future Regions)

- **Priority:** Medium (Blocked until non-US regional TikTok LIVE Creator Network onboarding is officially approved)
- **Status:** Backlog — ready to mirror to GitHub Issue on `Derek-Coleman-Associates-Corporation/sparked-live-site`
- **Current Behavior (US-Only Phase):**
  - On `/creators/` (US LIVE creators page), all **Apply to join** CTAs link directly to TikTok's official US LIVE Creator Network application URL (`https://www.tiktok.com/t/ZTAynpxHM/`, not `@sparkedlive`) to minimize click drop-off for US creators.
  - Non-US visitors continue to use `/international/` (`/uk/`, `/mexico/`, `/brazil/`) and `/apply/` for expressions of interest only, with zero US TikTok link leakage onto international pages.
- **Target Future Workflow (When Additional Regions Launch):**
  1. Restore region-aware routing from `/creators/` **Apply to join** into a country/region selector (`/apply/` or inline market router) once UK (`Sparked Live Network UK Ltd`), Mexico, or Brazil regional TikTok LIVE Creator Network Backstage workspaces are officially approved.
  2. Map each approved region (`US`, `UK`, `MX`, `BR`) strictly to its own region-matched TikTok LIVE Creator Network application link and localized terms/privacy notices (UK GDPR / IDTA, Mexico 2025 LFPDPPP *Aviso de Privacidad*, Brazil LGPD).
  3. Update `test_interest_flow.py` and `test_launch_gating.py` to enforce per-region link isolation so creators are never sent to an unsupported market's TikTok application link.

### Ready-to-Run GitHub Issue Command (Once `gh auth login` Is Refreshed)
```bash
gh issue create \
  --repo Derek-Coleman-Associates-Corporation/sparked-live-site \
  --title "Multi-region creator application routing when UK/Mexico/Brazil LIVE regions launch" \
  --body-file BACKLOG.md
```
