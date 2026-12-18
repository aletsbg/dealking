
import Link from "next/link";
import { notFound } from "next/navigation";
import DealAnalysis from "../../components/deal-analysis";

export const instant = false;

type Listing = {
  id: number;
  title: string;
  description?: string | null;
  source?: string | null;
  external_id?: string | null;
  url?: string | null;
  price: number;
  currency?: string;
  location?: string | null;
  category?: string | null;
  condition?: string | null;
  is_active?: boolean;
  first_seen_at?: string | null;
  last_seen_at?: string | null;
  product_features?: Record<string, unknown> | null;
};

const categoryNames: Record<string, string> = {
  gpu: "Видеокарта",
  cpu: "Процесор",
  desktop_computers: "Настолен компютър",
  ram: "RAM памет",
  storage: "Диск",
  motherboard: "Дънна платка",
  psu: "Захранване",
  cooling: "Охлаждане",
  other_components: "Друг компонент",
};

const featureNames: Record<string, string> = {
  brand: "Марка",
  model: "Модел",
  condition: "Състояние",
  cpu: "Процесор",
  gpu: "Видеокарта",
  gpu_edition: "Издание",
  memory_gb: "Памет",
  ram_type: "Тип RAM",
  ram_frequency_mhz: "Честота на RAM",
  storage_capacity_gb: "Капацитет",
  storage_type: "Тип диск",
  storage_interface: "Интерфейс",
  socket: "Socket",
  chipset: "Чипсет",
  power_w: "Мощност",
  vram_gb: "Видео памет",
};

const formatFeature = (key: string, value: unknown) => {
  if (typeof value === "boolean") return value ? "Да" : "Не";

  if (typeof value === "number") {
    if (key === "memory_gb" || key === "vram_gb") return `${value} GB`;
    if (key === "storage_capacity_gb") return `${value} GB`;
    if (key === "ram_frequency_mhz") return `${value} MHz`;
    if (key === "power_w") return `${value} W`;
  }

  return String(value);
};

const formatDate = (value?: string | null) => {
  if (!value) return "—";

  const date = new Date(value);

  if (Number.isNaN(date.getTime())) return "—";

  return new Intl.DateTimeFormat("bg-BG", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
};

export default async function ListingDetailPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  const listingId = Number(id);

  if (!Number.isInteger(listingId) || listingId <= 0) {
    notFound();
  }

  const apiUrl =
    process.env.DEALKING_API_URL ||
    "https://dealking-api-production.up.railway.app";

  let listing: Listing;

  try {
    const response = await fetch(`${apiUrl}/listings/${listingId}`, {
      cache: "no-store",
      next: { revalidate: 0 },
    });

    if (response.status === 404) {
      notFound();
    }

    if (!response.ok) {
      throw new Error(`API returned ${response.status}`);
    }

    listing = await response.json();
  } catch (error) {
    console.error("Listing detail API error:", error);
    throw new Error("Неуспешно зареждане на обявата от DealKing API.");
  }

  const features = Object.entries(listing.product_features || {}).filter(
    ([key, value]) => key !== "category" && value !== null && value !== ""
  );

  const price = new Intl.NumberFormat("bg-BG", {
    style: "currency",
    currency: listing.currency || "EUR",
    maximumFractionDigits: 2,
  }).format(Number(listing.price) || 0);

  return (
    <main className="dashboard">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">D</div>
          <div>
            <div className="brand-name">DealKing</div>
            <div className="brand-subtitle">INTELLIGENCE PLATFORM</div>
          </div>
        </div>

        <div className="nav-label">WORKSPACE</div>

        <nav className="navigation">
          <Link className="nav-item" href="/">
            <span>◫</span> Dashboard
          </Link>
          <Link className="nav-item active" href="/#listings">
            <span>▤</span> Всички обяви
          </Link>
          <a className="nav-item" href="/#opportunities">
            <span>✦</span> Възможности
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="connection-indicator">
            <span className="status-dot" />
            <div>
              <strong>API Connected</strong>
              <small>Production environment</small>
            </div>
          </div>
          <div className="sidebar-version">DEALKING v0.1.0</div>
        </div>
      </aside>

      <section className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            <Link href="/">Workspace</Link>
            <span>/</span>
            <Link href="/#listings">Обяви</Link>
            <span>/</span>
            Listing #{listing.id}
          </div>

          <div className="topbar-right">
            <span className="live-indicator">
              <span className="status-dot" /> LIVE DATA
            </span>
            <div className="avatar">DK</div>
          </div>
        </header>

        <div className="page-content">
          <div style={{ marginBottom: 28 }}>
            <Link
              href="/#listings"
              style={{
                color: "#8995a8",
                textDecoration: "none",
                fontSize: 13,
              }}
            >
              ← Обратно към всички обяви
            </Link>
          </div>

          <section className="welcome-row">
            <div>
              <div className="eyebrow">LISTING INTELLIGENCE</div>
              <h1>{listing.title}</h1>
              <p>
                {categoryNames[listing.category || ""] ||
                  listing.category ||
                  "Некатегоризиран продукт"}{" "}
                · Обява #{listing.id}
              </p>
            </div>

            <div className="date-label">
              <span>●</span>{" "}
              {listing.is_active === false ? "Неактивна" : "Активна обява"}
            </div>
          </section>

          <section className="stats-grid">
            <article className="stat-card">
              <div className="stat-top">
                <span>ОБЯВЕНА ЦЕНА</span>
                <span className="stat-icon">€</span>
              </div>
              <div className="stat-value">{price}</div>
              <div className="stat-description">Цена от продавача</div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>КАТЕГОРИЯ</span>
                <span className="stat-icon">▤</span>
              </div>
              <div className="stat-value" style={{ fontSize: 21 }}>
                {categoryNames[listing.category || ""] ||
                  listing.category ||
                  "—"}
              </div>
              <div className="stat-description">Продуктова категория</div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>ИЗТОЧНИК</span>
                <span className="stat-icon purple">◎</span>
              </div>
              <div className="stat-value">
                {listing.source?.toUpperCase() || "—"}
              </div>
              <div className="stat-description">Marketplace платформа</div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>ЛОКАЦИЯ</span>
                <span className="stat-icon green">⌖</span>
              </div>
              <div className="stat-value" style={{ fontSize: 21 }}>
                {listing.location || "—"}
              </div>
              <div className="stat-description">Местоположение на обявата</div>
            </article>
          </section>

          <section className="listings-section" style={{ marginTop: 24 }}>
            <div className="section-heading">
              <div>
                <div className="eyebrow">PRODUCT INTELLIGENCE</div>
                <h2>Характеристики на продукта</h2>
                <p>Автоматично извлечени от заглавието и описанието.</p>
              </div>
              <div className="result-count">
                {features.length} характеристики
              </div>
            </div>

            {features.length > 0 ? (
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(210px, 1fr))",
                  gap: 12,
                  padding: 22,
                }}
              >
                {features.map(([key, value]) => (
                  <div
                    key={key}
                    style={{
                      background: "#151a24",
                      border: "1px solid #252d3b",
                      borderRadius: 9,
                      padding: 16,
                    }}
                  >
                    <div
                      style={{
                        color: "#8995a8",
                        fontSize: 11,
                        textTransform: "uppercase",
                        marginBottom: 9,
                      }}
                    >
                      {featureNames[key] || key.replaceAll("_", " ")}
                    </div>
                    <div style={{ fontSize: 15, fontWeight: 600 }}>
                      {formatFeature(key, value)}
                    </div>
                  </div>
                ))}
              </div>
            ) : (
              <div className="empty-state" style={{ padding: 40 }}>
                <strong>Няма извлечени характеристики</strong>
                <span>
                  За тази обява все още няма налични продуктови данни.
                </span>
              </div>
            )}
          </section>

          <section className="listings-section" style={{ marginTop: 24 }}>
            <div className="section-heading">
              <div>
                <div className="eyebrow">MARKETPLACE INFORMATION</div>
                <h2>Информация за обявата</h2>
                <p>Данни, записани в DealKing.</p>
              </div>
            </div>

            <div style={{ padding: 22 }}>
              <div
                style={{
                  display: "grid",
                  gridTemplateColumns: "repeat(auto-fit, minmax(220px, 1fr))",
                  gap: 24,
                }}
              >
                <div>
                  <div className="eyebrow">EXTERNAL ID</div>
                  <p>{listing.external_id || "—"}</p>
                </div>

                <div>
                  <div className="eyebrow">CONDITION</div>
                  <p>{listing.condition || "—"}</p>
                </div>

                <div>
                  <div className="eyebrow">FIRST SEEN</div>
                  <p>{formatDate(listing.first_seen_at)}</p>
                </div>

                <div>
                  <div className="eyebrow">LAST SEEN</div>
                  <p>{formatDate(listing.last_seen_at)}</p>
                </div>
              </div>

              {listing.description && (
                <div style={{ marginTop: 24 }}>
                  <div className="eyebrow">DESCRIPTION</div>
                  <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.7 }}>
                    {listing.description}
                  </p>
                </div>
              )}

              {listing.url && (
                <div style={{ marginTop: 24 }}>
                  <a
                    href={listing.url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="date-label"
                    style={{
                      display: "inline-flex",
                      textDecoration: "none",
                    }}
                  >
                    Отвори оригиналната обява ↗
                  </a>
                </div>
              )}
            </div>
          </section>

          <section
            className="listings-section"
            style={{ marginTop: 24 }}
            id="opportunities"
          >
            <div className="section-heading">
              <div>
                <div className="eyebrow">DEAL ANALYSIS</div>
                <h2>Анализ на офертата</h2>
                <p>
                  Пазарна оценка, потенциална печалба и препоръчителна цена за покупка.
                </p>
              </div>
            </div>

            <DealAnalysis
              listingId={listing.id}
              askingPrice={Number(listing.price) || 0}
              currency={listing.currency || "EUR"}
            />
          </section>

          <footer className="footer">
            <span>© 2026 DealKing Intelligence</span>
            <span>Built for smarter deals.</span>
          </footer>
        </div>
      </section>
    </main>
  );
}
