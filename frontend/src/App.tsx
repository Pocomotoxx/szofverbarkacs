import { useState } from "react";
import { useTranslation } from "react-i18next";

import { tokenStore } from "./api-client/client";
import { LanguageSwitcher } from "./components/LanguageSwitcher";
import { WorkOrdersPage } from "./pages/WorkOrdersPage";

export function App() {
  const { t } = useTranslation();
  const [token, setToken] = useState(tokenStore.get() ?? "");
  const [active, setActive] = useState(Boolean(tokenStore.get()));

  return (
    <main>
      <header>
        <h1>{t("app.title")}</h1>
        <LanguageSwitcher />
      </header>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          tokenStore.set(token.trim());
          setActive(Boolean(token.trim()));
        }}
      >
        <label>
          {t("auth.tokenLabel")}{" "}
          <input
            type="password"
            value={token}
            placeholder={t("auth.tokenPlaceholder")}
            onChange={(e) => setToken(e.target.value)}
          />
        </label>{" "}
        <button type="submit">{t("auth.save")}</button>
      </form>

      {active ? <WorkOrdersPage key={token} /> : <p>{t("auth.signedOut")}</p>}
    </main>
  );
}
