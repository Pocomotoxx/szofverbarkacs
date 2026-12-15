import { useEffect, useState } from "react";
import { useTranslation } from "react-i18next";

import { api } from "../api-client/client";
import type { components } from "../api-client/schema";

type WorkOrder = components["schemas"]["WorkOrderOut"];
type Status = "loading" | "ready" | "unauthorized" | "error";

const STATES = ["draft", "ready", "running", "waiting_review", "closed"] as const;

export function WorkOrdersPage() {
  const { t, i18n } = useTranslation();
  const [state, setState] = useState<string>("");
  const [result, setResult] = useState<{
    filter: string;
    status: Exclude<Status, "loading">;
    orders: WorkOrder[];
  } | null>(null);

  useEffect(() => {
    let cancelled = false;
    const done = (status: Exclude<Status, "loading">, orders: WorkOrder[] = []) =>
      !cancelled && setResult({ filter: state, status, orders });
    void api
      .GET("/api/v1/orders", { params: { query: state ? { state } : {} } })
      .then(({ data, response }) => {
        if (response.status === 401) return done("unauthorized");
        return data ? done("ready", data) : done("error");
      })
      .catch(() => done("error"));
    return () => {
      cancelled = true;
    };
  }, [state]);

  const loaded = result !== null && result.filter === state;
  const status: Status = loaded ? result.status : "loading";
  const orders = loaded ? result.orders : [];

  const date = new Intl.DateTimeFormat(i18n.language, { dateStyle: "medium", timeStyle: "short" });

  return (
    <section>
      <h2>{t("orders.title")}</h2>
      <label>
        {t("orders.filter")}{" "}
        <select value={state} onChange={(e) => setState(e.target.value)}>
          <option value="">{t("orders.all")}</option>
          {STATES.map((s) => (
            <option key={s} value={s}>
              {t(`state.${s}`)}
            </option>
          ))}
        </select>
      </label>

      {status === "loading" && <p>{t("orders.loading")}</p>}
      {status === "unauthorized" && <p role="alert">{t("orders.errors.unauthorized")}</p>}
      {status === "error" && <p role="alert">{t("orders.errors.generic")}</p>}
      {status === "ready" && orders.length === 0 && <p>{t("orders.empty")}</p>}
      {status === "ready" && orders.length > 0 && (
        <table>
          <thead>
            <tr>
              <th>{t("orders.number")}</th>
              <th>{t("orders.name")}</th>
              <th>{t("orders.state")}</th>
              <th>{t("orders.created")}</th>
            </tr>
          </thead>
          <tbody>
            {orders.map((o) => (
              <tr key={o.id}>
                <td>{o.number}</td>
                <td>{o.title}</td>
                <td>{t(`state.${o.state}`, { defaultValue: o.state })}</td>
                <td>{date.format(new Date(o.created_at))}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
