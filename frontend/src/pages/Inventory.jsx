import { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api.js";
import { currentYear, yearOptions } from "../hooks.js";

// Farm-wide yearly crop inventory, laid out like the AFSC AgriStability Crop Inventory
// Worksheet (Schedule 2). Separate from the field-level crop records — it never edits them.

const BALANCE_TOLERANCE = 1;

const NUMBER_FIELDS = [
  ["acres", "Acres"],
  ["yield_per_acre", "Yield / acre"],
  ["starting_inventory", "Starting inventory"],
  ["quantity_produced", "Quantity produced"],
  ["landlord_share", "Landlord share"],
  ["purchases", "Purchases"],
  ["sales", "Sales"],
  ["amount_fed", "Amount fed"],
  ["seed_used", "Seed used"],
  ["ending_inventory", "Ending inventory"],
  ["ending_fmv", "Ending FMV ($)"],
];

const SUMMARY_FIELDS = [
  ["total_acres_farmed", "Total acres farmed"],
  ["crop_share_acres", "Crop share acres (landlord share)"],
  ["unseedable_acres", "Unseedable acres"],
];

function fmt(value) {
  if (value === null || value === undefined || value === "") return "—";
  const num = Number(value);
  return Number.isFinite(num) ? num.toLocaleString(undefined, { maximumFractionDigits: 2 }) : String(value);
}

function num(value) {
  if (value === null || value === undefined || value === "") return 0;
  const n = Number(value);
  return Number.isFinite(n) ? n : 0;
}

// Same rule as the API's computed fields; used to preview the balance while typing.
function computeBalance(v) {
  const expected =
    num(v.starting_inventory) +
    num(v.quantity_produced) -
    num(v.landlord_share) +
    num(v.purchases) -
    num(v.sales) -
    num(v.amount_fed) -
    num(v.seed_used);
  const difference = num(v.ending_inventory) - expected;
  return { expected, difference, balanced: Math.abs(difference) <= BALANCE_TOLERANCE + 1e-9 };
}

function BalanceCell({ expected, difference, balanced, unit }) {
  if (balanced) return <span className="balance-ok">✓ Balances</span>;
  const d = Number(difference);
  return (
    <span className="balance-warn">
      ⚠ Off by {fmt(Math.abs(d))} {unit}
      <br />
      <small>
        Calculated ending {fmt(expected)} ({d > 0 ? "entered is higher" : "entered is lower"})
      </small>
    </span>
  );
}

function boolToForm(v) {
  return v === true ? "yes" : v === false ? "no" : "";
}

function formToBool(v) {
  return v === "yes" ? true : v === "no" ? false : null;
}

function emptyRow(year) {
  const row = { crop_year: year, crop: "", grade: "", unit: "bu", contract: "", irrigated: "", notes: "" };
  NUMBER_FIELDS.forEach(([k]) => (row[k] = ""));
  return row;
}

function rowToForm(row) {
  const form = { ...emptyRow(row.crop_year) };
  Object.keys(form).forEach((k) => {
    if (row[k] !== null && row[k] !== undefined) form[k] = row[k];
  });
  form.contract = boolToForm(row.contract);
  form.irrigated = boolToForm(row.irrigated);
  return form;
}

function formToPayload(form) {
  const payload = {
    crop_year: Number(form.crop_year),
    crop: form.crop.trim(),
    grade: form.grade?.trim() || null,
    unit: form.unit || "bu",
    contract: formToBool(form.contract),
    irrigated: formToBool(form.irrigated),
    notes: form.notes?.trim() || null,
  };
  NUMBER_FIELDS.forEach(([k]) => {
    payload[k] = form[k] === "" || form[k] === null ? null : Number(form[k]);
  });
  return payload;
}

function InventoryForm({ initial, isNew, onSaved, onCancel, onDeleted }) {
  const [form, setForm] = useState(initial);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const cardRef = useRef(null);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const preview = computeBalance(form);

  // On a phone the form opens below the table, out of sight — bring it into view.
  useEffect(() => {
    cardRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, []);

  async function save() {
    if (!form.crop.trim()) return setError("Crop is required.");
    if (!form.crop_year) return setError("Crop year is required.");
    setSaving(true);
    setError("");
    try {
      const payload = formToPayload(form);
      if (isNew) await api.create("crop-inventory", payload);
      else await api.update("crop-inventory", initial.id, payload);
      onSaved();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  async function remove() {
    if (!window.confirm(`Delete the ${form.crop || "inventory"} row for ${form.crop_year}? This cannot be undone.`)) return;
    setSaving(true);
    try {
      await api.remove("crop-inventory", initial.id);
      onDeleted();
    } catch (err) {
      setError(err.message);
      setSaving(false);
    }
  }

  return (
    <div className="record-form-card inventory-form" ref={cardRef}>
      <h3>{isNew ? "Add inventory row" : `Edit ${initial.crop}${initial.grade ? ` (grade ${initial.grade})` : ""}`}</h3>
      <div className="form-grid">
        <label>
          Crop year *
          <input type="number" inputMode="numeric" value={form.crop_year} onChange={(e) => set("crop_year", e.target.value)} />
        </label>
        <label>
          Crop *
          <input type="text" value={form.crop} placeholder="e.g. Yellow Peas" onChange={(e) => set("crop", e.target.value)} />
        </label>
        <label>
          Grade
          <input type="text" value={form.grade} placeholder="1, 2, 3" onChange={(e) => set("grade", e.target.value)} />
        </label>
        <label>
          Unit
          <select value={form.unit} onChange={(e) => set("unit", e.target.value)}>
            <option value="bu">bu</option>
            <option value="MT">MT</option>
            <option value="t">t</option>
            <option value="lb">lb</option>
          </select>
        </label>
        <label>
          Contract
          <select value={form.contract} onChange={(e) => set("contract", e.target.value)}>
            <option value="">—</option>
            <option value="yes">Yes</option>
            <option value="no">No</option>
          </select>
        </label>
        <label>
          Irrigated
          <select value={form.irrigated} onChange={(e) => set("irrigated", e.target.value)}>
            <option value="">—</option>
            <option value="yes">Yes</option>
            <option value="no">No</option>
          </select>
        </label>
        {NUMBER_FIELDS.map(([k, label]) => (
          <label key={k}>
            {label}
            <input type="number" inputMode="decimal" step="any" value={form[k]} onChange={(e) => set(k, e.target.value)} />
          </label>
        ))}
        <label className="span-all">
          Notes
          <textarea rows={2} value={form.notes} onChange={(e) => set("notes", e.target.value)} />
        </label>
      </div>
      <p className={preview.balanced ? "balance-ok" : "balance-warn"}>
        {preview.balanced
          ? `✓ Balances: calculated ending ${fmt(preview.expected)} ${form.unit}`
          : `⚠ Calculated ending is ${fmt(preview.expected)} ${form.unit}, but ${fmt(num(form.ending_inventory))} is entered (off by ${fmt(Math.abs(preview.difference))}). You can still save.`}
      </p>
      {error && <p className="error-text">{error}</p>}
      <div className="form-actions">
        <button className="btn" onClick={save} disabled={saving}>
          {saving ? "Saving…" : "Save"}
        </button>
        <button className="btn secondary" onClick={onCancel} disabled={saving}>
          Cancel
        </button>
        {!isNew && (
          <button className="btn danger" onClick={remove} disabled={saving}>
            Delete
          </button>
        )}
      </div>
    </div>
  );
}

function SummaryCard({ year, summary, onChanged }) {
  const [editing, setEditing] = useState(false);
  const [form, setForm] = useState({});
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  function start() {
    const f = { notes: summary?.notes ?? "" };
    SUMMARY_FIELDS.forEach(([k]) => (f[k] = summary?.[k] ?? ""));
    setForm(f);
    setError("");
    setEditing(true);
  }

  async function save() {
    setSaving(true);
    setError("");
    const payload = { crop_year: year, notes: form.notes?.trim() || null };
    SUMMARY_FIELDS.forEach(([k]) => (payload[k] = form[k] === "" ? null : Number(form[k])));
    try {
      if (summary) await api.update("inventory-year-summary", summary.id, payload);
      else await api.create("inventory-year-summary", payload);
      setEditing(false);
      onChanged();
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  if (editing) {
    return (
      <div className="record-form-card inventory-form">
        <h3>{year} totals</h3>
        <div className="form-grid">
          {SUMMARY_FIELDS.map(([k, label]) => (
            <label key={k}>
              {label}
              <input
                type="number"
                inputMode="decimal"
                step="any"
                value={form[k]}
                onChange={(e) => setForm((f) => ({ ...f, [k]: e.target.value }))}
              />
            </label>
          ))}
          <label className="span-all">
            Notes
            <textarea rows={2} value={form.notes} onChange={(e) => setForm((f) => ({ ...f, notes: e.target.value }))} />
          </label>
        </div>
        {error && <p className="error-text">{error}</p>}
        <div className="form-actions">
          <button className="btn" onClick={save} disabled={saving}>
            {saving ? "Saving…" : "Save"}
          </button>
          <button className="btn secondary" onClick={() => setEditing(false)} disabled={saving}>
            Cancel
          </button>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="stat-grid">
        {SUMMARY_FIELDS.map(([k, label]) => (
          <div className="stat-tile" key={k}>
            <div className="value">{fmt(summary?.[k])}</div>
            <div className="label">{label}</div>
          </div>
        ))}
      </div>
      {summary?.notes && <p className="muted-note">{summary.notes}</p>}
      <button className="btn secondary big-tap" onClick={start}>
        {summary ? "Edit totals" : `+ Add ${year} totals`}
      </button>
    </div>
  );
}

function NameMapEditor({ onChanged }) {
  const [pairs, setPairs] = useState([]);
  const [inv, setInv] = useState("");
  const [rec, setRec] = useState("");
  const [error, setError] = useState("");

  async function load() {
    try {
      setPairs(await api.list("crop-name-map"));
    } catch (err) {
      setError(err.message);
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function add() {
    if (!inv.trim() || !rec.trim()) return setError("Fill in both names.");
    setError("");
    try {
      await api.create("crop-name-map", { inventory_crop: inv.trim(), record_crop: rec.trim() });
      setInv("");
      setRec("");
      await load();
      onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  async function remove(p) {
    if (!window.confirm(`Stop matching "${p.inventory_crop}" with "${p.record_crop}"?`)) return;
    try {
      await api.remove("crop-name-map", p.id);
      await load();
      onChanged();
    } catch (err) {
      setError(err.message);
    }
  }

  return (
    <details className="name-map">
      <summary>Crop name matching ({pairs.length})</summary>
      <p className="muted-note">
        Matches an inventory crop name to the name used on field crop records. Identical names always match.
      </p>
      <table className="record-table">
        <thead>
          <tr>
            <th>Inventory name</th>
            <th>Field record name</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {pairs.map((p) => (
            <tr key={p.id}>
              <td>{p.inventory_crop}</td>
              <td>{p.record_crop}</td>
              <td className="row-actions">
                <button className="btn secondary small-btn" onClick={() => remove(p)}>
                  Remove
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="form-grid" style={{ marginTop: "0.75rem" }}>
        <label>
          Inventory name
          <input type="text" value={inv} placeholder="Spring Wheat" onChange={(e) => setInv(e.target.value)} />
        </label>
        <label>
          Field record name
          <input type="text" value={rec} placeholder="Hard Red Spring Wheat" onChange={(e) => setRec(e.target.value)} />
        </label>
      </div>
      {error && <p className="error-text">{error}</p>}
      <button className="btn secondary big-tap" onClick={add} style={{ marginTop: "0.75rem" }}>
        + Add name match
      </button>
    </details>
  );
}

export default function Inventory() {
  const [rows, setRows] = useState([]);
  const [summaries, setSummaries] = useState([]);
  const [crossCheck, setCrossCheck] = useState(null);
  const [year, setYear] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [editing, setEditing] = useState(null); // null | "new" | row id
  const [reloadKey, setReloadKey] = useState(0);
  const reload = () => setReloadKey((k) => k + 1);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    Promise.all([api.list("crop-inventory"), api.list("inventory-year-summary")])
      .then(([inv, sums]) => {
        if (cancelled) return;
        setRows(inv);
        setSummaries(sums);
        setError("");
        // Default to the latest crop year that has any inventory data.
        const latest = Math.max(0, ...inv.map((r) => r.crop_year), ...sums.map((s) => s.crop_year));
        setYear((y) => y ?? (latest || currentYear()));
      })
      .catch((err) => !cancelled && setError(err.message))
      .finally(() => !cancelled && setLoading(false));
    return () => {
      cancelled = true;
    };
  }, [reloadKey]);

  useEffect(() => {
    if (year === null) return;
    let cancelled = false;
    api
      .crossCheck(year)
      .then((data) => !cancelled && setCrossCheck(data))
      .catch((err) => !cancelled && setError(err.message));
    return () => {
      cancelled = true;
    };
  }, [year, reloadKey]);

  const years = useMemo(() => {
    const set = new Set([...yearOptions(8), ...rows.map((r) => r.crop_year), ...summaries.map((s) => s.crop_year)]);
    if (year) set.add(year);
    return [...set].sort((a, b) => b - a);
  }, [rows, summaries, year]);

  const yearRows = rows.filter((r) => r.crop_year === year);
  const summary = summaries.find((s) => s.crop_year === year);
  const unbalanced = yearRows.filter((r) => !r.balanced).length;

  function changeYear(y) {
    setEditing(null);
    setCrossCheck(null);
    setYear(y);
  }

  function saved() {
    setEditing(null);
    reload();
  }

  if (year === null) return <p className="empty-state">{loading ? "Loading inventory…" : error}</p>;

  return (
    <div>
      <div className="card">
        <div className="inventory-header">
          <h2>Crop Inventory</h2>
          <label className="inventory-year">
            Crop year
            <select value={year} onChange={(e) => changeYear(Number(e.target.value))}>
              {years.map((y) => (
                <option key={y} value={y}>
                  {y}
                </option>
              ))}
            </select>
          </label>
        </div>
        <p className="muted-note">
          Whole-farm totals from the AFSC Crop Inventory Worksheet. Crop year {year} covers Nov 1, {year - 1} to Oct 31,{" "}
          {year}.
        </p>
        {error && <p className="error-text">{error}</p>}
        {unbalanced > 0 && (
          <p className="balance-warn banner">
            ⚠ {unbalanced} row{unbalanced === 1 ? " doesn't" : "s don't"} balance: starting + produced − landlord share +
            purchases − sales − fed − seed should equal ending inventory (±{BALANCE_TOLERANCE}).
          </p>
        )}

        {yearRows.length > 0 ? (
          <div className="table-scroll">
            <table className="record-table inventory-table">
              <thead>
                <tr>
                  <th className="sticky-col">Crop</th>
                  <th>Grade</th>
                  <th>Acres</th>
                  <th>Yield/ac</th>
                  <th>Starting</th>
                  <th>Produced</th>
                  <th>Landlord share</th>
                  <th>Sales</th>
                  <th>Seed</th>
                  <th>Ending</th>
                  <th>Balance</th>
                </tr>
              </thead>
              <tbody>
                {yearRows.map((r) => (
                  <tr key={r.id} className={r.balanced ? "" : "row-warn"}>
                    <td className="sticky-col">
                      <strong>{r.crop}</strong>
                      {r.unit !== "bu" && <div className="muted-note">{r.unit}</div>}
                      <button
                        className="btn secondary small-btn row-edit-btn"
                        onClick={() => setEditing(r.id)}
                        disabled={editing !== null}
                      >
                        Edit
                      </button>
                    </td>
                    <td>{r.grade || "—"}</td>
                    <td>{fmt(r.acres)}</td>
                    <td>{fmt(r.yield_per_acre)}</td>
                    <td>{fmt(r.starting_inventory)}</td>
                    <td>{fmt(r.quantity_produced)}</td>
                    <td>{fmt(r.landlord_share)}</td>
                    <td>{fmt(r.sales)}</td>
                    <td>{fmt(r.seed_used)}</td>
                    <td>{fmt(r.ending_inventory)}</td>
                    <td className="balance-col">
                      <BalanceCell
                        expected={r.computed_ending_inventory}
                        difference={r.balance_difference}
                        balanced={r.balanced}
                        unit={r.unit}
                      />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          !loading && editing !== "new" && <p className="empty-state">No inventory entered for {year}.</p>
        )}

        {editing === "new" && (
          <InventoryForm initial={emptyRow(year)} isNew onSaved={saved} onCancel={() => setEditing(null)} />
        )}
        {typeof editing === "number" && (
          <InventoryForm
            key={editing}
            initial={{ ...rowToForm(rows.find((r) => r.id === editing)), id: editing }}
            onSaved={saved}
            onDeleted={saved}
            onCancel={() => setEditing(null)}
          />
        )}
        {editing === null && (
          <button className="btn big-tap" onClick={() => setEditing("new")} style={{ marginTop: "0.75rem" }}>
            + Add inventory row
          </button>
        )}
      </div>

      <div className="card">
        <h2>{year} farm totals</h2>
        <SummaryCard key={`${year}-${summary?.id ?? "none"}`} year={year} summary={summary} onChanged={reload} />
      </div>

      <div className="card">
        <h2>Field cross-check</h2>
        <p className="muted-note">
          Inventory acres compared with the field acres on {year} crop records. Differences over{" "}
          {crossCheck ? fmt(crossCheck.threshold_acres) : 10} acres are highlighted.
        </p>
        {crossCheck && crossCheck.rows.length > 0 ? (
          <div className="table-scroll">
            <table className="record-table">
              <thead>
                <tr>
                  <th>Crop</th>
                  <th>Inventory acres</th>
                  <th>Field-record acres</th>
                  <th>Difference</th>
                </tr>
              </thead>
              <tbody>
                {crossCheck.rows.map((r) => (
                  <tr key={r.crop} className={r.flagged ? "row-warn" : ""}>
                    <td>
                      {r.crop}
                      {r.matched_record_crops.length > 0 &&
                        r.matched_record_crops.some((m) => m.toLowerCase() !== r.crop.toLowerCase()) && (
                          <div className="muted-note">= {r.matched_record_crops.join(", ")}</div>
                        )}
                    </td>
                    <td>{fmt(r.inventory_acres)}</td>
                    <td>
                      {fmt(r.field_record_acres)}
                      {r.field_count > 0 && (
                        <div className="muted-note">
                          {r.field_count} field{r.field_count === 1 ? "" : "s"}
                        </div>
                      )}
                    </td>
                    <td>{r.flagged ? <strong>⚠ {fmt(r.difference)}</strong> : fmt(r.difference)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <p className="empty-state">{crossCheck ? `No inventory or crop records for ${year}.` : "Loading…"}</p>
        )}
        <NameMapEditor onChanged={reload} />
      </div>
    </div>
  );
}
