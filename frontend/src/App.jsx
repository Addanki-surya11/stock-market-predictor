import { useState } from 'react'
import axios from 'axios'
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { Search, TrendingUp, TrendingDown, Activity, Newspaper, ShieldAlert, Sparkles, Brain, Radar, Gauge, ArrowUpRight, ArrowDownRight, CircleAlert } from 'lucide-react'
import './index.css'

function App() {
  const [ticker, setTicker] = useState('')
  const [loading, setLoading] = useState(false)
  const [marketQuery, setMarketQuery] = useState('')
  const [marketLoading, setMarketLoading] = useState(false)
  const [data, setData] = useState(null)
  const [error, setError] = useState(null)
  const [notice, setNotice] = useState('')
  const [candidates, setCandidates] = useState([])
  const [queryLabel, setQueryLabel] = useState('')
  const [marketStocks, setMarketStocks] = useState([])
  const [marketNotice, setMarketNotice] = useState('')

  const formatCurrency = (value) => {
    const number = Number(value || 0)
    return `₹${number.toLocaleString(undefined, { maximumFractionDigits: 2 })}`
  }

  const formatNumber = (value) => Number(value || 0).toLocaleString()

  const formatPercent = (value) => `${Number(value || 0).toFixed(2)}%`

  const getVerdictTone = (suggestion) => {
    const value = (suggestion || 'Hold').toLowerCase()
    if (value.includes('strong buy')) return 'success'
    if (value === 'buy') return 'success-soft'
    if (value.includes('strong sell')) return 'danger'
    if (value === 'sell') return 'danger-soft'
    return 'neutral'
  }

  const getVerdictIcon = (suggestion) => {
    const value = (suggestion || 'Hold').toLowerCase()
    if (value.includes('buy')) return <ArrowUpRight size={18} />
    if (value.includes('sell')) return <ArrowDownRight size={18} />
    return <CircleAlert size={18} />
  }

  const getVerdictCopy = (suggestion, nowAction) => {
    const value = (suggestion || 'Hold').toLowerCase()
    if (value.includes('strong buy')) return 'AI sees a strong upside setup. Scale in carefully, not all at once.'
    if (value === 'buy') return 'AI is leaning bullish. A staged entry is safer than chasing.'
    if (value.includes('strong sell')) return 'AI sees serious downside risk. Protect capital and consider exit.'
    if (value === 'sell') return 'AI is bearish enough to reduce exposure or book profits.'
    if (nowAction === 'Buy') return 'Price is near a buy zone. Entry is acceptable with discipline.'
    if (nowAction === 'Sell') return 'Price is near a sell zone. This is a reasonable trimming area.'
    return 'No clear edge right now. Wait for confirmation and avoid impulsive entries.'
  }

  const tomorrowSummary = data?.prediction?.tomorrow_summary || 'Tomorrow outlook is not available.'

  const handleSearch = async (e) => {
    e.preventDefault()
    if (!ticker) return
    
    setLoading(true)
    setError(null)
    setNotice('')
    setCandidates([])
    setQueryLabel(ticker)
    
    try {
      const response = await axios.get(`http://localhost:8000/api/analyze?ticker=${ticker}`)
      if (response.data.needs_selection) {
        setData(null)
        setCandidates(response.data.candidates || [])
        setNotice(response.data.message || 'Multiple matches found. Please choose one.')
        return
      }
      if (response.data.error) {
        setError(response.data.error)
      } else {
        setData(response.data)
      }
    } catch (err) {
      setError("Failed to fetch data. Ensure backend is running.")
    } finally {
      setLoading(false)
    }
  }

  const handleCandidateSelect = async (symbol, name) => {
    setTicker(symbol)
    setQueryLabel(name || symbol)
    setCandidates([])
    setLoading(true)
    setError(null)
    setNotice('')

    try {
      const response = await axios.get(`http://localhost:8000/api/analyze?ticker=${symbol}`)
      if (response.data.error) {
        setError(response.data.error)
      } else {
        setData(response.data)
      }
    } catch (err) {
      setError('Failed to fetch data. Ensure backend is running.')
    } finally {
      setLoading(false)
    }
  }

  const loadMarketUniverse = async (query = '') => {
    setMarketLoading(true)
    setMarketNotice('')

    try {
      const response = await axios.get(`http://localhost:8000/api/market-universe?query=${encodeURIComponent(query)}&limit=120`)
      setMarketStocks(response.data.stocks || [])
      setMarketNotice(
        response.data.query
          ? `Showing ${response.data.count || 0} market matches for "${response.data.query}".`
          : `Showing ${response.data.count || 0} stocks from the current market universe.`
      )
    } catch (err) {
      setMarketStocks([])
      setMarketNotice('Could not load the market list right now. Try again after the backend settles.')
    } finally {
      setMarketLoading(false)
    }
  }

  const renderSuggestionBadge = (suggestion) => {
    const s = (suggestion || 'Hold').toLowerCase().replace(/\s+/g, '-')
    return (
      <span className={`suggestion-badge badge-${s}`}>
        {suggestion}
      </span>
    )
  }

  const renderMiniStat = (label, value, hint) => (
    <div className="mini-stat-card">
      <span className="mini-stat-label">{label}</span>
                      <div className="mini-stat-value">{value}</div>
      {hint && <span className="mini-stat-hint">{hint}</span>}
    </div>
  )

  const buildChartData = () => {
    if (!data) return []

    const base = (data.historical_data || []).map((row) => ({
      ...row,
      PredictedClose: null,
    }))

    const trendPoints = data.predicted_trend || []
    if (trendPoints.length === 2 && base.length > 0) {
      base[base.length - 1].PredictedClose = trendPoints[0].PredictedClose
      base.push({
        Date: trendPoints[1].Date,
        Close: null,
        MA_10: null,
        PredictedClose: trendPoints[1].PredictedClose,
      })
    }

    return base
  }

  const verdict = data?.prediction?.strong_suggestion || data?.prediction?.suggestion || 'Hold'
  const tone = getVerdictTone(verdict)
  const nowAction = data?.prediction?.timing?.now_action || 'Hold'

  return (
    <div className="app-shell">
      <div className="bg-orb orb-left" />
      <div className="bg-orb orb-right" />

      <main className="app-container">
        <header className="hero-panel glass-card">
          <div className="hero-copy">
            <div className="eyebrow">
              <Brain size={16} /> AI Stock Copilot
            </div>
            <h1>Understand a stock in one screen.</h1>
            <p>
              Search a ticker or company name to get live price, market structure, short-term and long-term outlook,
              and a direct AI suggestion for buy, sell, or wait.
            </p>
          </div>

          <form className="search-panel" onSubmit={handleSearch}>
            <div className="search-field">
              <Search size={18} />
              <input
                type="text"
                className="search-input"
                placeholder="Enter stock name or ticker, for example AAPL or Apple"
                value={ticker}
                onChange={(e) => setTicker(e.target.value.toUpperCase())}
              />
            </div>
            <button type="submit" className="search-button" disabled={loading}>
              {loading ? 'Analyzing...' : 'Analyze Stock'}
            </button>
          </form>
        </header>

        {error && <div className="error-banner">{error}</div>}

        {notice && <div className="info-banner">{notice}</div>}

        {candidates.length > 0 && (
          <div className="glass-card section-card match-picker">
            <div className="section-header">
              <div>
                <div className="section-kicker">Choose exact stock</div>
                <h3>We found multiple matches for &quot;{queryLabel || ticker}&quot;</h3>
                <p className="picker-note">Pick the exact company so the analysis, rupee conversion, and prediction stay accurate. Broad names like Tata can map to many listed companies.</p>
              </div>
              <CircleAlert size={20} />
            </div>
            <div className="candidate-grid">
              {candidates.map((candidate) => (
                <button
                  key={candidate.symbol}
                  type="button"
                  className="candidate-card"
                  onClick={() => handleCandidateSelect(candidate.symbol, candidate.name)}
                >
                  <strong>{candidate.symbol}</strong>
                  <span>{candidate.name}</span>
                  <small>{candidate.exchange} • {candidate.quote_type}</small>
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="glass-card section-card market-browser">
          <div className="section-header">
            <div>
              <div className="section-kicker">Market Universe</div>
              <h3>Browse stocks currently available in the market</h3>
              <p className="picker-note">This list is broader than a single ticker search and is useful when you want to scan the current market instead of typing one symbol.</p>
            </div>
            <Radar size={20} />
          </div>

          <div className="market-toolbar">
            <div className="market-field">
              <Search size={18} />
              <input
                type="text"
                className="search-input"
                placeholder="Filter the market list, for example bank or Tata"
                value={marketQuery}
                onChange={(e) => setMarketQuery(e.target.value)}
              />
            </div>
            <button type="button" className="search-button secondary-button" onClick={() => loadMarketUniverse(marketQuery)} disabled={marketLoading}>
              {marketLoading ? 'Loading...' : 'Find stocks'}
            </button>
            <button type="button" className="search-button" onClick={() => loadMarketUniverse('')} disabled={marketLoading}>
              Browse all
            </button>
          </div>

          {marketNotice && <div className="info-banner market-banner">{marketNotice}</div>}

          {marketLoading && (
            <div className="loading-panel compact-loading">
              <div className="spinner" />
              <div>
                <h3>Loading market universe</h3>
                <p>Collecting a broad set of listed stocks from the live market directory.</p>
              </div>
            </div>
          )}

          {marketStocks.length > 0 && !marketLoading && (
            <div className="market-chip-grid">
              {marketStocks.map((stock) => (
                <button
                  key={stock.symbol}
                  type="button"
                  className="market-chip"
                  onClick={() => handleCandidateSelect(stock.symbol, stock.name)}
                >
                  <strong>{stock.symbol}</strong>
                  <span>{stock.name}</span>
                  <small>{stock.exchange} • {stock.quote_type}</small>
                </button>
              ))}
            </div>
          )}

          {!marketLoading && marketStocks.length === 0 && (
            <p className="empty-state">Use the search box above to load a broad market list, then pick any stock to analyze it.</p>
          )}
        </div>

        {loading && (
          <div className="loading-panel glass-card">
            <div className="spinner" />
            <div>
              <h3>Building the AI view</h3>
              <p>Collecting market data, news sentiment, technical signals, and recommendation zones.</p>
            </div>
          </div>
        )}

        {data && !loading && (
          <div className="dashboard-layout">
            <section className={`verdict-banner glass-card verdict-${tone}`}>
              <div className="verdict-left">
                <div className="eyebrow">
                  <Sparkles size={16} /> AI Verdict
                </div>
                <div className="verdict-title-row">
                  <h2>{data.stock_details?.company_name || data.ticker}</h2>
                  {renderSuggestionBadge(verdict)}
                </div>
                <p className="verdict-copy">{getVerdictCopy(verdict, nowAction)}</p>
              </div>
              <div className="verdict-right">
                <div className="verdict-action">{data.prediction?.market_recommendation || nowAction}</div>
                <div className="verdict-price">{formatCurrency(data.price_snapshot?.current_price || data.prediction?.current_price_inr || data.prediction?.current_price)}</div>
                <span className="verdict-subcopy">Current price in INR</span>
              </div>
            </section>

            <section className="metrics-grid">
              {renderMiniStat('Current Price', formatCurrency(data.price_snapshot?.current_price || data.prediction?.current_price_inr || data.prediction?.current_price), 'Live market price')}
              {renderMiniStat('Tomorrow Move', `${formatCurrency(data.prediction?.tomorrow_change_inr)} (${formatPercent(data.prediction?.tomorrow_change_pct)})`, 'Increase or decrease')}
              {renderMiniStat('Expected Return', formatPercent(data.prediction?.expected_return_pct), 'Next-day model view')}
              {renderMiniStat('Confidence', `${data.prediction?.confidence ?? 0}%`, 'Model confidence')}
              {renderMiniStat('Risk', data.prediction?.risk_level || 'Unknown', 'Volatility-based')}
              {renderMiniStat('Market Call', data.prediction?.market_recommendation || nowAction, 'Buy / Sell / Wait')}
            </section>

            <section className="content-grid">
              <div className="main-column">
                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Company Overview</div>
                      <h3>Stock details</h3>
                    </div>
                    <Radar size={20} />
                  </div>
                  <div className="detail-grid">
                    <div><span>Company</span><strong>{data.stock_details?.company_name || data.ticker}</strong></div>
                    <div><span>Symbol</span><strong>{data.stock_details?.symbol || data.ticker}</strong></div>
                    <div><span>Sector</span><strong>{data.stock_details?.sector || 'N/A'}</strong></div>
                    <div><span>Industry</span><strong>{data.stock_details?.industry || 'N/A'}</strong></div>
                    <div><span>Exchange</span><strong>{data.stock_details?.exchange || 'N/A'}</strong></div>
                    <div><span>Market Cap</span><strong>{formatNumber(data.stock_details?.market_cap_in_inr || data.stock_details?.market_cap)}</strong></div>
                  </div>
                </div>

                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Live Market Data</div>
                      <h3>Price snapshot</h3>
                    </div>
                    <Gauge size={20} />
                  </div>
                  <div className="detail-grid three-col">
                    <div><span>Previous close</span><strong>{formatCurrency(data.price_snapshot?.previous_close)}</strong></div>
                    <div><span>Day change</span><strong>{formatCurrency(data.price_snapshot?.day_change)} ({formatPercent(data.price_snapshot?.day_change_pct)})</strong></div>
                    <div><span>Day range</span><strong>{formatCurrency(data.price_snapshot?.day_low)} - {formatCurrency(data.price_snapshot?.day_high)}</strong></div>
                    <div><span>52W range</span><strong>{formatCurrency(data.price_snapshot?.fifty_two_week_low)} - {formatCurrency(data.price_snapshot?.fifty_two_week_high)}</strong></div>
                    <div><span>Volume</span><strong>{formatNumber(data.price_snapshot?.volume)}</strong></div>
                    <div><span>Avg volume</span><strong>{formatNumber(data.price_snapshot?.avg_volume)}</strong></div>
                  </div>
                </div>

                <div className="glass-card section-card chart-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Trend + Forecast</div>
                      <h3>Price chart</h3>
                    </div>
                    <Activity size={20} />
                  </div>
                  <div className="chart-container large-chart">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={buildChartData()}>
                        <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.08)" />
                        <XAxis dataKey="Date" stroke="#94a3b8" fontSize={12} tickMargin={10} />
                        <YAxis domain={['auto', 'auto']} stroke="#94a3b8" fontSize={12} tickMargin={10} tickFormatter={(val) => `₹${Number(val).toFixed(0)}`} />
                        <Tooltip contentStyle={{ backgroundColor: 'rgba(15, 23, 42, 0.96)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '12px' }} itemStyle={{ color: '#fff' }} />
                        <Legend />
                        <Line type="monotone" dataKey="Close" stroke="#60a5fa" strokeWidth={3} dot={false} name="Actual Price" />
                        <Line type="monotone" dataKey="MA_10" stroke="#a78bfa" strokeWidth={2} dot={false} strokeDasharray="5 5" name="10-Day MA" />
                        <Line type="monotone" dataKey="PredictedClose" stroke="#34d399" strokeWidth={3} strokeDasharray="6 4" dot={{ r: 4 }} name="Predicted Trend" />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">News + Sentiment</div>
                      <h3>What the market is saying</h3>
                    </div>
                    <Newspaper size={20} />
                  </div>
                  <div className={`sentiment-pill sentiment-${data.sentiment?.label || 'neutral'}`}>
                    {data.sentiment?.label?.toUpperCase?.() || 'NEUTRAL'} sentiment
                    <span>{formatPercent((data.sentiment?.score || 0) * 100)}</span>
                  </div>
                  <div className="news-list">
                    {(data.news || []).length > 0 ? data.news.map((item, i) => (
                      <div key={i} className="news-item">
                        <h4>{item}</h4>
                      </div>
                    )) : <p className="empty-state">No recent news headlines were returned for this ticker.</p>}
                  </div>
                </div>
              </div>

              <aside className="side-column">
                <div className="glass-card section-card focus-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">AI Recommendation</div>
                      <h3>{verdict}</h3>
                    </div>
                    <ShieldAlert size={20} />
                  </div>

                  <div className="decision-grid">
                    <div><span>Market phase</span><strong>{data.prediction?.market_phase || 'Unknown'}</strong></div>
                    <div><span>Now action</span><strong>{data.prediction?.market_recommendation || data.prediction?.timing?.now_action || 'Hold'}</strong></div>
                    <div><span>Predicted next close</span><strong>{formatCurrency(data.prediction?.predicted_price_inr || data.prediction?.predicted_price)}</strong></div>
                    <div><span>Trend</span><strong>{data.prediction?.trend || 'Unknown'}</strong></div>
                  </div>

                  <div className="callout-box">
                    <div className="callout-icon">{getVerdictIcon(verdict)}</div>
                    <div>
                      <strong>{data.prediction?.timing?.now_timing || 'Wait for confirmation.'}</strong>
                      <p>{data.prediction?.recommendation_reason || 'No reason available.'}</p>
                    </div>
                  </div>

                  <div className="zone-stack">
                    <div className="zone-row buy-zone">
                      <span>Buy zone</span>
                      <strong>{formatCurrency(data.prediction?.timing?.buy_zone?.low)} - {formatCurrency(data.prediction?.timing?.buy_zone?.high)}</strong>
                    </div>
                    <div className="zone-row sell-zone">
                      <span>Sell zone</span>
                      <strong>{formatCurrency(data.prediction?.timing?.sell_zone?.low)} - {formatCurrency(data.prediction?.timing?.sell_zone?.high)}</strong>
                    </div>
                  </div>
                </div>

                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Tomorrow Forecast</div>
                      <h3>What may happen next?</h3>
                    </div>
                    <Sparkles size={20} />
                  </div>
                  <div className="analysis-block">
                    <span>{data.prediction?.tomorrow_direction || 'Unknown'}</span>
                    <p>{tomorrowSummary}</p>
                    <small>Forecast model target: {formatCurrency(data.prediction?.predicted_price_inr || data.prediction?.predicted_price)}</small>
                  </div>
                </div>

                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Short Term</div>
                      <h3>Momentum view</h3>
                    </div>
                    <TrendingUp size={20} />
                  </div>
                  <div className="analysis-block">
                    <span>{data.prediction?.short_term?.bias || 'Neutral'}</span>
                    <p>{data.prediction?.short_term?.outlook || 'No short-term outlook available.'}</p>
                    <small>{data.prediction?.short_term?.timing || 'No timing guidance available.'}</small>
                  </div>
                </div>

                <div className="glass-card section-card">
                  <div className="section-header">
                    <div>
                      <div className="section-kicker">Long Term</div>
                      <h3>Trend view</h3>
                    </div>
                    <TrendingDown size={20} />
                  </div>
                  <div className="analysis-block">
                    <span>{data.prediction?.long_term?.bias || 'Neutral'}</span>
                    <p>{data.prediction?.long_term?.outlook || 'No long-term outlook available.'}</p>
                  </div>
                </div>
              </aside>
            </section>
          </div>
        )}
      </main>
    </div>
  )
}

export default App
