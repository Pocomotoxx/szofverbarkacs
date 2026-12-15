import createClient, { type Middleware } from "openapi-fetch";

import { currentLanguage } from "../i18n";
import type { paths } from "./schema";

const TOKEN_KEY = "factory.token";

export const tokenStore = {
  get: () => sessionStorage.getItem(TOKEN_KEY),
  set: (token: string) => sessionStorage.setItem(TOKEN_KEY, token),
  clear: () => sessionStorage.removeItem(TOKEN_KEY),
};

const headers: Middleware = {
  onRequest({ request }) {
    const token = tokenStore.get();
    if (token) request.headers.set("Authorization", `Bearer ${token}`);
    request.headers.set("Accept-Language", currentLanguage());
    return request;
  },
};

export const api = createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE ?? "" });
api.use(headers);
