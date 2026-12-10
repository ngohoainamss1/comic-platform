/**
 * functions/auth/[[path]].js
 * Cloudflare Pages Function - forward /auth/* sang Worker qua Service Binding.
 *
 * Cung Service Binding "API" nhu functions/api/[[path]].js.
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