
import { connection } from "next/server";
import Dashboard from "./components/dashboard";

export const instant = false;

export default async function Home() {
  await connection();

  const apiUrl =
    process.env.DEALKING_API_URL ||
    "https://dealking-api-production.up.railway.app";

  let listings = [];
  let apiError = false;

  try {
    const response = await fetch(`${apiUrl}/listings/`, {
      cache: "no-store",
    });

    if (!response.ok) {
      throw new Error(`API returned ${response.status}`);
    }

    const data = await response.json();

    listings = Array.isArray(data)
      ? data
      : data.items || data.listings || [];
  } catch (error) {
    console.error("DealKing API error:", error);
    apiError = true;
  }

  return <Dashboard listings={listings} apiError={apiError} />;
}
