import type { MetadataRoute } from "next";
export const dynamic = "force-static";
export default function manifest(): MetadataRoute.Manifest {
  return {
    id: "/", name: "MARGIN AI", short_name: "MARGIN", description: "Honest, specific feedback on college application essays.",
    start_url: "/dashboard", scope: "/", display: "standalone", background_color: "#0e1433", theme_color: "#0e1433", categories: ["education", "productivity"],
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" }, { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
    shortcuts: [{ name: "New essay", url: "/essays/new" }, { name: "Ask the books", url: "/library" }],
  };
}
