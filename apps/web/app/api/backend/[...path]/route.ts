
import { NextRequest } from "next/server";

const API_URL =
  process.env.DEALKING_API_URL ||
  "https://dealking-api-production.up.railway.app";

type RouteContext = {
  params: Promise<{ path: string[] }>;
};

async function proxyRequest(
  request: NextRequest,
  context: RouteContext,
  method: "GET" | "POST"
) {
  try {
    const { path } = await context.params;

    const targetUrl =
      `${API_URL}/${path.map(encodeURIComponent).join("/")}` +
      request.nextUrl.search;

    const headers = new Headers();

    const contentType = request.headers.get("content-type");
    if (contentType) {
      headers.set("content-type", contentType);
    }

    const response = await fetch(targetUrl, {
      method,
      headers,
      body: method === "POST" ? await request.text() : undefined,
      cache: "no-store",
    });

    const responseBody = await response.arrayBuffer();

    return new Response(responseBody, {
      status: response.status,
      headers: {
        "Content-Type":
          response.headers.get("content-type") || "application/json",
        "Cache-Control": "no-store",
      },
    });
  } catch (error) {
    console.error("DealKing API proxy error:", error);

    return Response.json(
      { detail: "Неуспешна връзка с DealKing API." },
      { status: 502 }
    );
  }
}

export async function GET(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, context, "GET");
}

export async function POST(request: NextRequest, context: RouteContext) {
  return proxyRequest(request, context, "POST");
}
