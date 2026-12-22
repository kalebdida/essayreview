/** For a scene that can't be fetched, because the connection was lost or the site was updated meanwhile: the page goes on without it. */
export const missing = () => ({ default: () => null });
