# Data dictionary: catalogue.csv

100 funds, 111 columns. Rule version v3.2-2026-11-09.

Decimals: 0.0009 = 0.09%, 0.13 = 13%. Multi-value fields are separated by `|`.

## Core columns (use these in the app, filter and chat)

| Column | Source | Meaning | Values in catalogue |
|---|---|---|---|
| `fund_id` | calculated | Permanent ID for the fund (F00001…). Never changes between reruns. | 100 distinct values |
| `source_ticker` | instructor file / supplement | Ticker as written in the source (Bloomberg style, e.g. 'VFV CN'). | 100 distinct values |
| `yahoo_ticker` | Yahoo | Ticker that returned prices on Yahoo (e.g. VFV.TO, ZGEQ.NE, VEA). | 100 distinct values |
| `name` | instructor file / supplement | Fund name. | 100 distinct values |
| `issuer` | rule | Fund company, from the first words of the name. Unknown if not recognised. | BMO ; Brompton ; CI ; Columbia Threadneedle ; Dimensional ; Fidelity ; Franklin Templeton ; Global X ; Guardian ; Hamilton ; Invesco ; JPMorgan ; Mackenzie ; PIMCO ; ProShares ; Purpose ; TD ; Unknown ; Vanguard ; Wealthsimple ; abrdn ; iA Clarington ; iShares (BlackRock) |
| `data_origin` | calculated | instructor_file, or supplement (8 Canadian core funds added from issuer pages). | instructor_file ; supplement |
| `selection_bucket` | rule | Quota group the fund was selected in. Exactly one per fund. | asset_allocation ; commodity_broad_futures ; commodity_leveraged ; commodity_precious_physical ; equity_covered_call ; equity_emerging ; equity_factor_dividend ; equity_global ; equity_intl_developed ; equity_sector_theme ; equity_us ; fi_cash_ultrashort ; fi_core_aggregate ; fi_corporate ; fi_global_em ; fi_government_inflation ; fi_high_yield ; fi_short ; real_estate_canada ; real_estate_global_us ; supplement_balanced ; supplement_canada_bond ; supplement_canada_equity |
| `asset_class` | rule | Main asset class. Real Estate is economically equity but shown separately for customers. | Cash ; Commodity ; Equity ; Fixed Income ; Multi-Asset ; Real Estate |
| `asset_subclass` | rule | Finer type within the asset class (e.g. Corporate, All-equity portfolio, Precious metals (physical)). | All-equity portfolio ; Balanced portfolio ; Broad commodity ; Cash / money market ; Core / aggregate ; Corporate ; Equity ; Government ; High yield ; Inflation-linked ; Listed real estate / REITs ; Multi-sector ; Precious metals (physical) ; Precious metals (structure unconfirmed) ; Unknown |
| `bond_sector` | rule | Bond type for fixed income and cash; N.A. for other funds. | Cash ; Core / aggregate ; Corporate ; Government ; High yield ; Inflation-linked ; Multi-sector ; N.A. ; Unknown |
| `term_bucket` | rule / manual | Maturity group for bonds and cash (Ultra-short, Short, Mid, Long, Unknown); N.A. otherwise. Based on maturity words only; 'floating rate' is low duration, not short maturity. | Mid ; N.A. ; Short ; Ultra-short ; Unknown |
| `region` | rule | Main geographic exposure. '(likely)' means inferred from the listing because the name has no region word. | Canada ; Canada (likely) ; Emerging ; Global ; Global ex-Canada ; Global ex-US ; Intl Developed ; Multi-region ; N.A. (cash) ; N.A. (commodity) ; North America ; US ; US (likely) ; Unknown |
| `sector_focus` | rule | Industry focus for equity funds; Diversified if none; N.A. for non-equity. | Consumer ; Diversified ; Financials ; N.A. |
| `theme_tags` | rule / manual | Investment themes ('No specific theme' if none); multi-value, separated by |. | Clean energy / transition ; Innovation ; No specific theme |
| `other_exposure` | manual | Material exposure outside the main asset class, from issuer checks (e.g. 'Crypto ~3% (bitcoin ETF)'). 'None indicated' means not checked or none found, not proof of none. | Crypto ~3% (bitcoin ETF) ; None indicated |
| `sector_technology` | Yahoo / issuer page | Share of the WHOLE fund in Technology, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.6029, blank 33 |
| `sector_financial_services` | Yahoo / issuer page | Share of the WHOLE fund in Financial Services, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.9997, blank 33 |
| `sector_healthcare` | Yahoo / issuer page | Share of the WHOLE fund in Healthcare, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.1744, blank 33 |
| `sector_industrials` | Yahoo / issuer page | Share of the WHOLE fund in Industrials, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.4241, blank 33 |
| `sector_consumer_cyclical` | Yahoo / issuer page | Share of the WHOLE fund in Consumer Cyclical (close to GICS Consumer Discretionary), decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.6169, blank 33 |
| `sector_consumer_defensive` | Yahoo / issuer page | Share of the WHOLE fund in Consumer Defensive (close to GICS Consumer Staples), decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.3186, blank 33 |
| `sector_communication_services` | Yahoo / issuer page | Share of the WHOLE fund in Communication Services, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.1575, blank 33 |
| `sector_energy` | Yahoo / issuer page | Share of the WHOLE fund in Energy (oil, gas and related), decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.1796, blank 33 |
| `sector_basic_materials` | Yahoo / issuer page | Share of the WHOLE fund in Basic Materials, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.1814, blank 33 |
| `sector_utilities` | Yahoo / issuer page | Share of the WHOLE fund in Utilities, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.1861, blank 33 |
| `sector_real_estate` | Yahoo / issuer page | Share of the WHOLE fund in Real Estate, decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.9996, blank 33 |
| `sector_other` | Yahoo / issuer page | Share of the WHOLE fund in Other / unclassified (only from issuer pages that group small sectors), decimal (0.18 = 18%). Morningstar sector scheme via Yahoo. Blank for funds that hold no stocks. | min 0, max 0.061, blank 33 |
| `stock_share` | Yahoo / issuer page | Share of the fund held in stocks (Yahoo asset mix). The sector_* columns add up to this number. | min 0.5925, max 1.007, blank 33 |
| `top_sector` | calculated | Largest sector among the fund's stocks; N.A. for funds that hold no stocks. | Consumer Cyclical ; Financial Services ; Industrials ; N.A. ; Real Estate ; Technology |
| `top_sector_weight` | calculated | Weight of the top sector as a share of the fund's STOCKS (not of the whole fund). | min 0.1691, max 1, blank 33 |
| `management_style` | rule / manual | Passive, Active, Passive (likely), Passive (physical metal), N.A. (cash) or Unknown (name gives no evidence). | Active ; N.A. (cash) ; Passive ; Passive (likely) ; Passive (physical metal) ; Unknown |
| `strategy_tags` | rule | Strategy features such as Broad index, Factor, Dividend, Covered call, ESG, Asset allocation, Leveraged; multi-value, separated by |. | Asset allocation ; Broad index ; Covered call / options income ; Dividend ; ESG ; Factor: Equal weight ; Factor: Momentum ; Factor: Quality ; Factor: Value ; Leveraged ; Not stated |
| `trading_ccy` | rule, checked vs Yahoo | Currency the units trade in (CAD or USD). | CAD ; USD |
| `hedge_policy` | rule / manual | Hedged (name says so, or issuer-checked: see corrected_fields), Unhedged (likely) (CN-listed foreign exposure, no 'hedged' in name), or Not stated. | Hedged ; Not stated ; Unhedged (likely) |
| `hedge_target_ccy` | rule | Currency the fund hedges into (usually CAD); N.A. if not hedged. | CAD ; N.A. |
| `derivatives_indicated` | rule / manual | Yes (name), Yes (checked) (follows from an issuer-checked field, e.g. hedging), Needs verification, or Not indicated (the name gives no sign of derivatives; this is not proof of none). | Needs verification ; Not indicated ; Yes (checked) ; Yes (name) |
| `derivatives_purpose` | rule | Why derivatives are used (FX hedging, Options income, Futures exposure (likely), …); multi-value, separated by |. | FX hedging ; Futures exposure (likely) ; Leveraged or inverse exposure ; None indicated ; Options income ; Used per fund facts (holds stocks directly; not swap-based) |
| `leverage_direction` | rule | None indicated (no leverage word in the name; not independent proof of no leverage), Long (leveraged) or Inverse. | Long ; None indicated |
| `leverage_multiple` | rule | Target exposure multiple (1 = no leverage, 2 = 2x, negative = inverse); blank if leveraged but size not stated. | min 1, max 2, blank 0 |
| `reset_period` | rule / manual | Leverage reset period (Daily (name), Daily (issuer) or Unknown); N.A. for non-leveraged funds. | Daily (issuer) ; N.A. |
| `rebalancing` | rule | How the fund rebalances: tracks index rules (frequency unknown), target weights, manager discretion, daily reset, or Unknown. | Daily reset (issuer) ; Manager discretion ; N.A. (cash) ; N.A. (holds metal) ; Target weights ; Tracks index rules (frequency unknown) ; Unknown |
| `expense_ratio` | instructor file / issuer page | Annual cost as a decimal (0.0009 = 0.09%). Read expense_ratio_basis for what it measures. Already inside adjusted prices: never subtract it again from returns. | min 0.0003, max 0.0099, blank 0 |
| `expense_ratio_basis` | calculated | What the expense_ratio is and how it was checked: Issuer MER (checked date); Source file, matched issuer in the spot check; or Source file, metric and date unconfirmed (for some funds the source shows the management fee, not MER). | Issuer MER (corrected, checked 2026-11-09) ; Issuer MER (source value confirmed, checked 2026-11-09) ; Issuer MER (supplement, checked 2026-11-09) ; Source file; matched issuer in spot check ; Source file; metric and date unconfirmed |
| `aum_usd_m` | instructor file / issuer page | Fund assets in USD millions. | min 50.38, max 2.33e+05, blank 0 |
| `vol_ann` | calculated | Annualized volatility of monthly CAD total returns, as a decimal (0.13 = 13%). | min 0.004286, max 0.6333, blank 0 |
| `vol_n_returns` | calculated | Number of monthly returns used for vol_ann. | min 36, max 60, blank 0 |
| `vol_window_start` | calculated | First month in the volatility window. | 2021-11-30 ; 2021-12-31 ; 2022-02-28 ; 2022-10-31 ; 2023-03-31 ; 2023-06-30 ; 2023-07-31 ; 2023-08-31 ; 2023-11-30 |
| `vol_window_end` | calculated | Last month in the volatility window. | 2026-10-31 |
| `vol_bucket` | calculated | Low (< 8%), Medium (8% to 15%) or High (> 15%). | High ; Low ; Medium |
| `optimizer_eligible` | rule | Yes, or No for leveraged/inverse funds (catalogue only). | No ; Yes |
| `eligibility_reason` | rule | Why a fund is or isn't optimizer-eligible. | eligible ; leveraged or inverse: catalogue only (confirm with Q4) |
| `label_method` | calculated | rule, or rule + checked (at least one field verified and corrected from a source). | rule ; rule + checked |
| `corrected_fields` | manual | Fields overridden by corrections.csv; multi-value, separated by |. | derivatives_indicated ; derivatives_purpose ; expense_ratio ; hedge_policy ; hedge_target_ccy ; management_style ; other_exposure ; reset_period ; sector_focus ; theme_tags |
| `listing_exchange` | instructor file | CN (Canada) or US. | CN ; US |
| `avg_volume_30d` | instructor file | 30-day average trading volume (units). | min 1284, max 1.143e+07, blank 8 |
| `yield_12m` | instructor file | Trailing 12-month distribution yield, decimal. | min 0.0002, max 0.1578, blank 15 |
| `holdings_count` | instructor file | Number of holdings. | min 0, max 9048, blank 8 |

## Detail columns (tracing and audit)

| Column | Source | Meaning | Values in catalogue |
|---|---|---|---|
| `filled_slot_of` | calculated | Bucket whose slot this fund filled; differs from selection_bucket only when a slot overflowed. | asset_allocation ; commodity_broad_futures ; commodity_leveraged ; commodity_precious_physical ; equity_covered_call ; equity_emerging ; equity_factor_dividend ; equity_global ; equity_intl_developed ; equity_sector_theme ; equity_us ; fi_cash_ultrashort ; fi_core_aggregate ; fi_corporate ; fi_global_em ; fi_government_inflation ; fi_high_yield ; fi_short ; real_estate_canada ; real_estate_global_us ; supplement_balanced ; supplement_canada_bond ; supplement_canada_equity |
| `region_detail` | rule | More precise region wording (e.g. 'Developed ex-US ex-Canada'). | Asset allocation portfolio ; Canada ; Cash / money market ; Commodity exposure ; Developed ex North America ; Developed ex-US ; Developed markets ; Emerging markets ; Global ; Global ex-Canada ; Global ex-US (may include EM) ; International (developed or incl. EM unclear) ; No region word ; No region word; Canadian listing ; No region word; US listing ; US + Canada ; United States |
| `stock_share_basis` | calculated | Where stock_share comes from: Yahoo asset mix, issuer page (1 - cash), or assumed 100% (no Yahoo asset mix). | Yahoo asset mix ; issuer page (1 - cash) |
| `sector_source` | calculated | Source of the sector weights (Yahoo Finance, or the issuer page with its URL). | Issuer page (GICS mapped to Morningstar names): https://bmogam.com/ca-en/products/exchange-traded-fund/bmo-global-equity-fund-active-etf-series-zgeq/ ; N.A. (sector weights apply to stock-holding funds only) ; Yahoo Finance (Morningstar sectors) |
| `sector_asof` | Yahoo / issuer page | Date of the sector weights: Yahoo download date (Yahoo gives no as-of date) or the date on the issuer page. Weights are a snapshot, unlike the 5-year volatility. | 2026-11-11 ; 2026-11-11 (download date) |
| `yahoo_currency` | Yahoo | Trading currency reported by Yahoo, used to check trading_ccy. | CAD ; USD |
| `ccy_check` | calculated | match / MISMATCH / Yahoo currency unavailable. | match |
| `n_valid_returns` | calculated | Monthly returns available in the window (from Part 2). | min 36, max 60, blank 0 |
| `vol_ccy` | calculated | Currency the volatility is measured in (CAD). | CAD |
| `vol_method` | calculated | How vol_ann was calculated. | monthly total-return std (sample) x sqrt(12); own window, min 36 returns |
| `volatility_status` | calculated | calculated, or short history: not calculated. | calculated |
| `first_month_end` | calculated | First month-end with a price inside the window. | 2021-10-31 ; 2021-11-30 ; 2022-01-31 ; 2022-09-30 ; 2023-02-28 ; 2023-05-31 ; 2023-06-30 ; 2023-07-31 ; 2023-10-31 |
| `price_status` | calculated | ok if prices were found and saved. | ok |
| `rule_version` | rule | Version of the classification rules used. | v3.2-2026-11-09 |
| `bucket_rank` | calculated | Rank within the bucket's candidate list (largest AUM first). | min 1, max 17, blank 0 |
| `candidate_type` | calculated | primary or backup candidate. | primary |
| `symbol` | calculated | Ticker without the exchange code. | 100 distinct values |
| `yahoo_ticker_candidate` | calculated | First Yahoo ticker tried (before any .NE fallback). | 92 distinct values |
| `source_file` | calculated | Which source file the row came from. | Instructor global ETF master file (ETF_List_Data.xlsx) ; Issuer website (data/manual/supplement.csv) |
| `source_sheet` | instructor file | Instructor sheet name (or equivalent sheet for supplements). | BOND ETFs ; Commodity ETF ; Equity ETF ; Real Estate ETF |
| `source_row` | instructor file | Excel row in the instructor file; blank for supplements. | min 2, max 2065, blank 8 |
| `source_block` | instructor file | Block number inside the sheet (kept for reference, not used). | min 1, max 7, blank 8 |
| `source_data_asof` | instructor file / supplement | As-of date of the source: unknown for the instructor file (asked instructor); issuer-page check date for supplements. | issuer page checked 2026-11-09 ; unknown (ask instructor) |
| `trading_ccy_method` | rule | How trading_ccy was set. | rule: exchange + '/U' suffix (to cross-check with Yahoo) |
| `fund_type_source` | instructor file | Fund type as given in the source (bond sheet has none). | ETF |
| `fund_type_status` | calculated | Fund type used for eligibility (bond rows assumed ETF). | ETF ; ETF (assumed: bond sheet has no Fund Type column) |
| `tracking_error_1y` | instructor file | 1-year NAV tracking error, decimal (not available for bond-sheet funds). | min 0.000345, max 0.5874, blank 42 |
| `ytd_return_source` | instructor file | YTD return snapshot from the source; currency and date unconfirmed, not used in calculations. | min -0.5654, max 0.4672, blank 8 |
| `ytd_flow_source` | instructor file | YTD fund flow from the source; units unconfirmed. | min -105.7, max 2.702e+04, blank 8 |
| `flow_1m_source` | instructor file | 1-month fund flow from the source; units unconfirmed. | min -381.1, max 2670, blank 8 |
| `cross_source` | instructor file | 'Cross' field from the source; meaning unconfirmed. | Y |
| `primary_source` | instructor file | 'Primary' field from the source; meaning unconfirmed. | Y |
| `flag_expense_ratio_missing` | calculated | Source-file review flag from Part 1, set on the ORIGINAL source value (True = check it). Not updated after corrections. | False |
| `flag_expense_ratio_zero` | calculated | Source-file review flag from Part 1, set on the ORIGINAL source value (True = check it). Not updated after corrections. | False ; True |
| `flag_expense_ratio_high` | calculated | Source-file review flag from Part 1, set on the ORIGINAL source value (True = check it). Not updated after corrections. | False |
| `expense_ratio_raw` | instructor file | Original text from the instructor file, kept for tracing. | 47 distinct values |
| `ytd_return_raw` | instructor file | Original text from the instructor file, kept for tracing. | 91 distinct values |
| `yield_12m_raw` | instructor file | Original text from the instructor file, kept for tracing. | 80 distinct values |
| `tracking_error_1y_raw` | instructor file | Original text from the instructor file, kept for tracing. | 59 distinct values |
| `aum_usd_m_raw` | instructor file | Original text from the instructor file, kept for tracing. | min 50.38, max 2.33e+05, blank 8 |
| `avg_volume_30d_raw` | instructor file | Original text from the instructor file, kept for tracing. | min 1284, max 1.143e+07, blank 8 |
| `ytd_flow_raw` | instructor file | Original text from the instructor file, kept for tracing. | min -105.7, max 2.702e+04, blank 8 |
| `flow_1m_raw` | instructor file | Original text from the instructor file, kept for tracing. | min -381.1, max 2670, blank 8 |
| `holdings_count_raw` | instructor file | Original text from the instructor file, kept for tracing. | min 0, max 9048, blank 8 |
| `supplement_source_url` | issuer page | Issuer page used for supplement data. | https://bmogam.com/ca-en/products/exchange-traded-fund/bmo-aggregate-bond-index-etf-zag/ ; https://www.blackrock.com/ca/investors/en/products/239449/ishares-balanced-income-coreportfoliotm-fund ; https://www.blackrock.com/ca/investors/en/products/239493/ishares-canadian-universe-bond-index-etf ; https://www.blackrock.com/ca/investors/en/products/239832/ishares-sptsx-60-index-etf ; https://www.blackrock.com/ca/investors/en/products/239837/ishares-sptsx-capped-composite-index-etf ; https://www.vanguard.ca/en/product/etf/asset-allocation/9578/vanguard-balanced-etf-portfolio ; https://www.vanguard.ca/en/product/etf/equity/9561/vanguard-ftse-canada-all-cap-index-etf ; https://www.vanguard.ca/en/product/etf/fixed-income/9552/vanguard-canadian-aggregate-bond-index-etf |
| `name_normalized` | rule | Cleaned upper-case name the rules read. | 100 distinct values |
| `exposure_key` | rule | Key used to cap duplicates of the same exposure (max 2). | ALL COUNTRY ; EAFE ; Hedged ; NASDAQ 100 ; Not stated ; S&P 500 ; S&P/TSX ; S&P/TSX 60 ; TOTAL MARKET ; Unhedged (likely) ; equity_covered_call ; equity_factor_dividend ; equity_global ; equity_intl_developed ; equity_us ; real_estate_canada ; supplement_canada_equity |
| `stage1_eligible` | calculated | Passed the Stage 1 filters. | min 1, max 1, blank 0 |
| `stage1_reason` | calculated | Stage 1 result or reason for exclusion. | eligible |
| `tried` | Yahoo | Yahoo tickers tried, in order. |  FCMO.NE ;  FEQT.NE ;  QTIP.NE ;  VBG.NE ;  VBU.NE ;  XGGB.NE ;  ZGEQ.NE ; AGQ ; BFIN.TO ; BNDX ; BUYW ; CASH.TO ; CCOM.TO ; CGL.TO ; CGR.TO ; DFSD ; EFV ; EMC ; EQL.TO ; ERTH ; FCIV.TO ; FCMO.TO  ; FCUQ.TO ; FCUV.TO ; FEQT.TO  ; FLHY ; FSB.TO ; GUTB-U.TO ; HEQT.TO ; HXDM.TO ; HXQ.TO ; IAGG ; IBDY ; ICPB.TO ; IEMG ; INCO ; JPST ; KILO.TO ; LDUR ; MINT ; PBD ; PDBC ; QQC-F.TO ; QQCC.TO ; QTIP.TO  ; QUIG.TO ; QUU.TO ; RIT.TO ; SGOL ; SMAX.TO ; TGRE.TO ; TMAT ; TPU.TO ; VAB.TO ; VBAL.TO ; VBG.TO  ; VBU.TO  ; VCN.TO ; VEA ; VEE.TO ; VEF.TO ; VEQT.TO ; VFV.TO ; VIU.TO ; VNQ ; VSP.TO ; VUN.TO ; VXC.TO ; VXUS ; WSRD.TO ; XAW.TO ; XBAL.TO ; XBB.TO ; XEC.TO ; XEF.TO ; XEM.TO ; XEQT.TO ; XFH.TO ; XGGB.TO  ; XIC.TO ; XIU.TO ; XQQ.TO ; XRE.TO ; XSEM.TO ; XSP.TO ; XSTH.TO ; XUU.TO ; XWD.TO ; ZAG.TO ; ZBK.TO ; ZDM.TO ; ZEA.TO ; ZEM.TO ; ZGEQ.TO  ; ZHY.TO ; ZIC.TO ; ZJK.TO ; ZMU.TO ; ZNQ.TO ; ZRE.TO ; ZSP.TO ; ZUAG.TO ; ZUB.TO ; ZUS-U.TO ; ZWE.TO ; ZWH.TO ; ZWP.TO |
| `price_source` | calculated | Whether prices came from the saved cache or a new download. | cache |
| `n_month_ends` | calculated | Month-ends with a price inside the window. | min 37, max 61, blank 0 |
| `n_gap_months` | calculated | Missing months after the first price. | min 0, max 2, blank 0 |
| `n_stale_withheld` | calculated | Month-ends withheld because the last trade was more than max_stale_days before month-end. | min 0, max 1, blank 0 |