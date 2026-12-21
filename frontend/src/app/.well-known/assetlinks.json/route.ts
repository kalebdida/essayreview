/** Proves to Android that the Play Store app and this website belong together. Empty until the app's details are configured. */
export const dynamic = "force-dynamic";
export function GET() {
  const pkg = process.env.MARGIN_ANDROID_PACKAGE, fingerprints = process.env.MARGIN_ANDROID_SHA256?.split(",").map((s) => s.trim()).filter(Boolean);
  if (!pkg || !fingerprints?.length) return new Response("Not configured", { status: 404 });
  return Response.json([{ relation: ["delegate_permission/common.handle_all_urls"], target: { namespace: "android_app", package_name: pkg, sha256_cert_fingerprints: fingerprints } }]);
}
