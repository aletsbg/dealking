
"use client";

import { useMemo, useState } from "react";
import { useRouter } from "next/navigation";

type Listing = {
  id: number;
  title: string;
  source?: string;
  category?: string;
  price: number;
  currency?: string;
  location?: string;
  is_active?: boolean;
  product_features?: Record<string, unknown>;
};

type Props = {
  listings: Listing[];
  apiError: boolean;
};

const money = (value: number, currency = "EUR") =>
  new Intl.NumberFormat("bg-BG", {
    style: "currency",
    currency,
    maximumFractionDigits: 0,
  }).format(value);

const categoryNames: Record<string, string> = {
  gpu: "Видеокарти",
  cpu: "Процесори",
  desktop_computers: "Компютри",
  ram: "RAM памет",
  storage: "Дискове",
  motherboard: "Дънни платки",
  psu: "Захранвания",
  cooling: "Охлаждане",
  other_components: "Компоненти",
};

export default function Dashboard({ listings, apiError }: Props) {
  const router = useRouter();

  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("all");
  const [source, setSource] = useState("all");

  const categories = useMemo(
    () => [...new Set(listings.map((item) => item.category).filter(Boolean))],
    [listings]
  );

  const filtered = useMemo(() => {
    return listings.filter((item) => {
      const matchesSearch = item.title
        ?.toLowerCase()
        .includes(search.toLowerCase());

      const matchesCategory =
        category === "all" || item.category === category;

      const matchesSource =
        source === "all" || item.source === source;

      return matchesSearch && matchesCategory && matchesSource;
    });
  }, [listings, search, category, source]);

  const activeCount = listings.filter(
    (item) => item.is_active !== false
  ).length;

  const totalValue = listings.reduce(
    (sum, item) => sum + (Number(item.price) || 0),
    0
  );

  const openListing = (id: number) => {
    router.push(`/listings/${id}`);
  };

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
          <a className="nav-item active" href="#">
            <span>◫</span> Dashboard
          </a>
          <a className="nav-item" href="#listings">
            <span>▤</span> Всички обяви
          </a>
          <a className="nav-item" href="#opportunities">
            <span>✦</span> Възможности
          </a>
        </nav>

        <div className="sidebar-bottom">
          <div className="connection-indicator">
            <span
              className={apiError ? "status-dot offline" : "status-dot"}
            />
            <div>
              <strong>
                {apiError ? "API недостъпно" : "API Connected"}
              </strong>
              <small>Production environment</small>
            </div>
          </div>

          <div className="sidebar-version">DEALKING v0.1.0</div>
        </div>
      </aside>

      <section className="main-content">
        <header className="topbar">
          <div className="breadcrumb">
            Workspace <span>/</span> Dashboard
          </div>

          <div className="topbar-right">
            <span className="live-indicator">
              <span className="status-dot" /> LIVE DATA
            </span>
            <div className="avatar">DK</div>
          </div>
        </header>

        <div className="page-content">
          <section className="welcome-row">
            <div>
              <div className="eyebrow">OVERVIEW</div>
              <h1>Deal Intelligence</h1>
              <p>
                Откривай подценени оферти. Купувай умно. Печели повече.
              </p>
            </div>

            <div className="date-label">
              <span>◷</span> Production dashboard
            </div>
          </section>

          {apiError && (
            <div className="error-banner">
              <strong>Неуспешна връзка с API.</strong>
              <span>Провери дали production backend-ът е достъпен.</span>
            </div>
          )}

          <section className="stats-grid">
            <article className="stat-card">
              <div className="stat-top">
                <span>ОБЩО ОБЯВИ</span>
                <span className="stat-icon">▤</span>
              </div>
              <div className="stat-value">{listings.length}</div>
              <div className="stat-description">
                Записани в базата данни
              </div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>АКТИВНИ ОБЯВИ</span>
                <span className="stat-icon green">↗</span>
              </div>
              <div className="stat-value">{activeCount}</div>
              <div className="stat-description">Налични за анализ</div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>ОБЩА ОБЯВЕНА СТОЙНОСТ</span>
                <span className="stat-icon">€</span>
              </div>
              <div className="stat-value">{money(totalValue)}</div>
              <div className="stat-description">
                Сбор на всички записани цени
              </div>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span>ИЗТОЧНИЦИ</span>
                <span className="stat-icon purple">◎</span>
              </div>
              <div className="stat-value">
                {
                  new Set(
                    listings.map((item) => item.source).filter(Boolean)
                  ).size
                }
              </div>
              <div className="stat-description">
                Marketplace източници
              </div>
            </article>
          </section>

          <section className="listings-section" id="listings">
            <div className="section-heading">
              <div>
                <div className="eyebrow">MARKETPLACE MONITOR</div>
                <h2>Последни обяви</h2>
                <p>Всички оферти, събрани в DealKing.</p>
              </div>

              <div className="result-count">
                {filtered.length} резултата
              </div>
            </div>

            <div className="filters">
              <div className="search-box">
                <span>⌕</span>
                <input
                  value={search}
                  onChange={(event) => setSearch(event.target.value)}
                  placeholder="Търси продукт или модел..."
                />
              </div>

              <select
                value={category}
                onChange={(event) => setCategory(event.target.value)}
              >
                <option value="all">Всички категории</option>
                {categories.map((item) => (
                  <option key={item} value={item}>
                    {categoryNames[item!] || item}
                  </option>
                ))}
              </select>

              <select
                value={source}
                onChange={(event) => setSource(event.target.value)}
              >
                <option value="all">Всички източници</option>
                {[
                  ...new Set(
                    listings.map((item) => item.source).filter(Boolean)
                  ),
                ].map((item) => (
                  <option key={item} value={item}>
                    {item?.toUpperCase()}
                  </option>
                ))}
              </select>
            </div>

            <div className="table-wrapper">
              <table className="listings-table">
                <thead>
                  <tr>
                    <th>ПРОДУКТ</th>
                    <th>КАТЕГОРИЯ</th>
                    <th>ИЗТОЧНИК</th>
                    <th>ЛОКАЦИЯ</th>
                    <th>ЦЕНА</th>
                    <th>СТАТУС</th>
                  </tr>
                </thead>

                <tbody>
                  {filtered.map((item) => (
                    <tr
                      key={item.id}
                      onClick={() => openListing(item.id)}
                      onKeyDown={(event) => {
                        if (event.key === "Enter" || event.key === " ") {
                          event.preventDefault();
                          openListing(item.id);
                        }
                      }}
                      role="link"
                      tabIndex={0}
                      aria-label={`Отвори обява: ${item.title}`}
                      style={{ cursor: "pointer" }}
                    >
                      <td>
                        <div className="product-cell">
                          <div className="product-icon">▧</div>
                          <div>
                            <strong>{item.title}</strong>
                            <small>Listing #{item.id}</small>
                          </div>
                        </div>
                      </td>

                      <td>
                        <span className="category-tag">
                          {categoryNames[item.category || ""] ||
                            item.category ||
                            "—"}
                        </span>
                      </td>

                      <td>
                        <span className="source-label">
                          {item.source?.toUpperCase() || "—"}
                        </span>
                      </td>

                      <td className="location-cell">
                        {item.location || "—"}
                      </td>

                      <td className="price-cell">
                        {money(
                          Number(item.price) || 0,
                          item.currency || "EUR"
                        )}
                      </td>

                      <td>
                        <span
                          className={
                            item.is_active === false
                              ? "listing-status inactive"
                              : "listing-status"
                          }
                        >
                          <span />
                          {item.is_active === false
                            ? "Неактивна"
                            : "Активна"}
                        </span>
                      </td>
                    </tr>
                  ))}

                  {filtered.length === 0 && (
                    <tr>
                      <td colSpan={6}>
                        <div className="empty-state">
                          <div>⌕</div>
                          <strong>Няма намерени обяви</strong>
                          <span>
                            Промени търсенето или филтрите.
                          </span>
                        </div>
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            <div className="table-footer">
              Показани {filtered.length} от {listings.length} обяви
              <span>Данните се зареждат от DealKing API</span>
            </div>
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
