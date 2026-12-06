# Verified results (sample)

Number tested: `8178664200` (from cloud runner)

| Platform | Result | Notes |
|----------|--------|-------|
| Flipkart | REGISTERED | Stable HTTP |
| Amazon | REGISTERED | Playwright |
| Swiggy | REGISTERED | Playwright + page API |
| Myntra | NOT_REGISTERED | Stable |
| AJIO | NOT_REGISTERED / flaky | Better on home PC |
| Nykaa | NOT_REGISTERED | OK |
| Meesho | intermittent timeout | Retries in code |
| Blinkit | Cloudflare block | Use PROXY or home PC |
| Zepto | WAF timeout | Use PROXY or home PC |
| Toing | No reliable web form | App-centric |

On your own PC + Chrome, browser platforms improve a lot.
With residential PROXY, Blinkit/Zepto often start working.
