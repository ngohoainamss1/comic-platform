/**
 * functions/api/[[path]].js
 * Cloudflare Pages Function - forward /api/* sang Worker qua Service Binding.
 *
 * Cau hinh trong Pages dashboard:
 *   Settings -> Functions -> Service bindings
 *   Variable name: API  ->  Service: nebula-comics-api
 *
 * Neu dung Workers Routes thay vi binding thi file nay khong can thiet.
 */
export async function onRequest(context) {
  if (!context.env.API) {
    return new Response(
      JSON.stringify({ error: { code: "proxy_not_configured", message: "Service binding 'API' chua duoc cau hinh trong Pages." } }),
      { status: 502, headers: { "content-type": "application/json" } }
    );
  }
  return context.env.API.fetch(context.request);
}