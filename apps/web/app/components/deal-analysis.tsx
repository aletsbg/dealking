
"use client";

import { useCallback, useEffect, useState } from "react";

type Valuation = {
  status?: string;
  estimated_market_price?: number | null;
  comparable_count?: number;
  lowest_price?: number | null;
  highest_price?: number | null;
  confidence_score?: number;
  confidence_level?: string;
};

type Analysis = {
  purchase_price: number;
  estimated_market_price: number;
  additional_costs: number;
  expected_profit: number;
  roi: number;
  deal_score: number;
  deal_rating: string;
  meets_minimum_profit: boolean;
  maximum_recommended_purchase_price: number;
  meets_target_roi: boolean;
  recommendation: string;
};

type Props = {
  listingId: number;
  askingPrice: number;
  currency?: string;
};

const API_PATH = "/api/backend";

const money = (value?: number | null, currency = "EUR") => {
  if (value === null || value === undefined) return "—";

  return new Intl.NumberFormat("bg-BG", {
    style: "currency",
    currency,
    maximumFractionDigits: 2,
  }).format(value);
};

const recommendationNames: Record<string, string> = {
  excellent_deal: "Excellent Deal",
  good_deal: "Good Deal",
  fair_deal: "Fair Deal",
  overpriced: "Overpriced",
};

const ratingNames: Record<string, string> = {
  Excellent: "Excellent",
  "Very good": "Very Good",
  Average: "Average",
  Risky: "Risky",
  Unattractive: "Unattractive",
  "Below minimum profit": "Below Minimum Profit",
};

export default function DealAnalysis({
  listingId,
  askingPrice,
  currency = "EUR",
}: Props) {
  const [valuation, setValuation] = useState<Valuation | null>(null);
  const [analysis, setAnalysis] = useState<Analysis | null>(null);

  const [marketPrice, setMarketPrice] = useState("");
  const [additionalCosts, setAdditionalCosts] = useState("0");
  const [demandScore, setDemandScore] = useState(10);
  const [liquidityScore, setLiquidityScore] = useState(7);
  const [riskScore, setRiskScore] = useState(5);

  const [loadingValuation, setLoadingValuation] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);
  const [error, setError] = useState("");

  const loadValuation = useCallback(async () => {
    setLoadingValuation(true);

    try {
      const response = await fetch(
        `${API_PATH}/listings/${listingId}/valuation`,
        { cache: "no-store" }
      );

      if (!response.ok) {
        throw new Error(`Valuation API error: ${response.status}`);
      }

      const data: Valuation = await response.json();
      setValuation(data);

      if (data.estimated_market_price) {
        setMarketPrice(String(data.estimated_market_price));
      }
    } catch (err) {
      console.error("Valuation error:", err);
      setError("Неуспешно зареждане на автоматичната пазарна оценка.");
    } finally {
      setLoadingValuation(false);
    }
  }, [listingId]);

  useEffect(() => {
    loadValuation();
  }, [loadValuation]);

  const runAnalysis = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    const estimatedMarketPrice = Number(marketPrice);
    const costs = Number(additionalCosts);

    if (!Number.isFinite(estimatedMarketPrice) || estimatedMarketPrice <= 0) {
      setError("Въведи валидна пазарна цена, по-голяма от нула.");
      return;
    }

    if (!Number.isFinite(costs) || costs < 0) {
      setError("Допълнителните разходи не могат да бъдат отрицателни.");
      return;
    }

    setAnalyzing(true);
    setError("");
    setAnalysis(null);

    try {
      const response = await fetch(
        `${API_PATH}/listings/${listingId}/analyze`,
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
          },
          body: JSON.stringify({
            estimated_market_price: estimatedMarketPrice,
            additional_costs: costs,
            demand_score: demandScore,
            liquidity_score: liquidityScore,
            risk_score: riskScore,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : `Грешка при анализа: ${response.status}`
        );
      }

      setAnalysis(data.analysis || data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Неуспешен анализ на офертата."
      );
    } finally {
      setAnalyzing(false);
    }
  };

  const hasMarketPrice =
    valuation?.estimated_market_price !== null &&
    valuation?.estimated_market_price !== undefined &&
    valuation.estimated_market_price > 0;

  return (
    <div style={{ padding: 22 }}>
      {/* MARKET VALUATION */}

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
          gap: 12,
          marginBottom: 24,
        }}
      >
        <div className="stat-card">
          <div className="stat-top">
            <span>АВТОМАТИЧНА ПАЗАРНА ОЦЕНКА</span>
          </div>
          <div className="stat-value" style={{ fontSize: 23 }}>
            {loadingValuation
              ? "..."
              : money(valuation?.estimated_market_price, currency)}
          </div>
          <div className="stat-description">
            {hasMarketPrice
              ? "На база сравними обяви"
              : "Недостатъчно пазарни данни"}
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>СРАВНИМИ ОБЯВИ</span>
          </div>
          <div className="stat-value">
            {loadingValuation ? "..." : valuation?.comparable_count ?? 0}
          </div>
          <div className="stat-description">Необходими са поне 3</div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>НИВО НА УВЕРЕНОСТ</span>
          </div>
          <div className="stat-value" style={{ fontSize: 23 }}>
            {loadingValuation
              ? "..."
              : valuation?.confidence_level || "—"}
          </div>
          <div className="stat-description">
            Confidence score: {valuation?.confidence_score ?? 0}/100
          </div>
        </div>

        <div className="stat-card">
          <div className="stat-top">
            <span>ЦЕНА НА ПРОДАВАЧА</span>
          </div>
          <div className="stat-value" style={{ fontSize: 23 }}>
            {money(askingPrice, currency)}
          </div>
          <div className="stat-description">Текуща обявена цена</div>
        </div>
      </div>

      {/* MANUAL ANALYSIS FORM */}

      <div
        style={{
          border: "1px solid #252d3b",
          background: "#151a24",
          borderRadius: 9,
          padding: 20,
          marginBottom: 22,
        }}
      >
        <div className="eyebrow">MANUAL DEAL ANALYSIS</div>
        <h3 style={{ marginTop: 10, marginBottom: 6 }}>
          Параметри на анализа
        </h3>
        <p style={{ color: "#8995a8", fontSize: 13, marginBottom: 22 }}>
          Въведи очакваната продажна цена и оцени потенциала на продукта.
          Автоматичната оценка е ориентир, а не задължително условие.
        </p>

        <form onSubmit={runAnalysis}>
          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
              gap: 16,
            }}
          >
            <label className="analysis-field">
              <span>Очаквана пазарна цена ({currency})</span>
              <input
                type="number"
                min="0.01"
                step="0.01"
                required
                value={marketPrice}
                onChange={(e) => setMarketPrice(e.target.value)}
                placeholder="Например 550"
              />
              <small>За колко реалистично можеш да продадеш продукта?</small>
            </label>

            <label className="analysis-field">
              <span>Допълнителни разходи ({currency})</span>
              <input
                type="number"
                min="0"
                step="0.01"
                value={additionalCosts}
                onChange={(e) => setAdditionalCosts(e.target.value)}
              />
              <small>Транспорт, ремонт, такси и други разходи.</small>
            </label>
          </div>

          <div
            style={{
              borderTop: "1px solid #293244",
              marginTop: 24,
              paddingTop: 22,
            }}
          >
            <div className="eyebrow">PRODUCT EVALUATION</div>
            <h3 style={{ marginTop: 8, marginBottom: 18 }}>
              Оценка на потенциала
            </h3>

            <div
              style={{
                display: "grid",
                gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                gap: 20,
              }}
            >
              <label className="analysis-field">
                <span>Търсене: {demandScore}/20</span>
                <input
                  type="range"
                  min="0"
                  max="20"
                  step="1"
                  value={demandScore}
                  onChange={(e) => setDemandScore(Number(e.target.value))}
                />
                <small>Колко търсен е продуктът на пазара?</small>
              </label>

              <label className="analysis-field">
                <span>Ликвидност: {liquidityScore}/15</span>
                <input
                  type="range"
                  min="0"
                  max="15"
                  step="1"
                  value={liquidityScore}
                  onChange={(e) => setLiquidityScore(Number(e.target.value))}
                />
                <small>Колко лесно може да бъде препродаден?</small>
              </label>

              <label className="analysis-field">
                <span>Риск: {riskScore}/10</span>
                <input
                  type="range"
                  min="0"
                  max="10"
                  step="1"
                  value={riskScore}
                  onChange={(e) => setRiskScore(Number(e.target.value))}
                />
                <small>0 = нисък риск; 10 = много висок риск.</small>
              </label>
            </div>
          </div>

          {error && (
            <div
              style={{
                marginTop: 20,
                padding: 14,
                borderRadius: 8,
                border: "1px solid #713c45",
                background: "#29191e",
                color: "#ffadb5",
                fontSize: 13,
              }}
            >
              <strong>Възникна проблем:</strong> {error}
            </div>
          )}

          <button
            type="submit"
            disabled={analyzing || loadingValuation}
            style={{
              marginTop: 24,
              border: "1px solid #456fce",
              borderRadius: 8,
              background: analyzing ? "#253044" : "#315fc0",
              color: "#fff",
              padding: "13px 22px",
              fontSize: 13,
              fontWeight: 600,
              cursor: analyzing || loadingValuation ? "wait" : "pointer",
              opacity: analyzing || loadingValuation ? 0.7 : 1,
            }}
          >
            {analyzing ? "Анализирам офертата..." : "✦ Анализирай офертата"}
          </button>
        </form>
      </div>

      {/* ANALYSIS RESULTS */}

      {analysis && (
        <div>
          <div className="eyebrow">ANALYSIS RESULTS</div>
          <h3 style={{ marginTop: 10, marginBottom: 18 }}>
            Резултат от Deal Analysis
          </h3>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(180px, 1fr))",
              gap: 12,
            }}
          >
            <div className="stat-card">
              <div className="stat-top">
                <span>DEAL SCORE</span>
              </div>
              <div className="stat-value">
                {analysis.deal_score}
                <span style={{ fontSize: 14, color: "#8995a8" }}>/100</span>
              </div>
              <div className="stat-description">
                {ratingNames[analysis.deal_rating] || analysis.deal_rating}
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>ОЧАКВАНА ПЕЧАЛБА</span>
              </div>
              <div className="stat-value" style={{ fontSize: 23 }}>
                {money(analysis.expected_profit, currency)}
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>ROI</span>
              </div>
              <div className="stat-value">
                {analysis.roi.toFixed(1)}%
              </div>
            </div>

            <div className="stat-card">
              <div className="stat-top">
                <span>МАКСИМАЛНА ЦЕНА ЗА ПОКУПКА</span>
              </div>
              <div className="stat-value" style={{ fontSize: 23 }}>
                {money(
                  analysis.maximum_recommended_purchase_price,
                  currency
                )}
              </div>
            </div>
          </div>

          <div
            style={{
              marginTop: 16,
              padding: 20,
              border: "1px solid #293449",
              borderRadius: 9,
              background: "#151a24",
            }}
          >
            <div className="eyebrow">RECOMMENDATION</div>
            <h3 style={{ marginTop: 10, fontSize: 21 }}>
              {recommendationNames[analysis.recommendation] ||
                analysis.recommendation}
            </h3>

            <p style={{ color: "#aab5c5", fontSize: 13, marginTop: 10 }}>
              {analysis.meets_minimum_profit
                ? "Офертата покрива минималната цел за печалба от €50."
                : "Офертата не покрива минималната цел за печалба от €50."}
            </p>

            <p style={{ color: "#aab5c5", fontSize: 13, marginTop: 6 }}>
              {analysis.meets_target_roi
                ? "Покрива минималната цел за ROI от 20%."
                : "Не покрива минималната цел за ROI от 20%."}
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
