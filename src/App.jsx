import { useState } from "react";
import { checkPassword, HibpError } from "./api";
import "./styles.css";

function ResultPanel({ count }) {
  const isPwned = count > 0;
  return (
    <section className={`result-panel ${isPwned ? "result-danger" : "result-safe"}`} aria-live="polite">
      <div className="result-icon" aria-hidden="true">{isPwned ? "!" : "✓"}</div>
      <div>
        <p className="eyebrow">ผลการตรวจสอบ</p>
        <h2>{isPwned ? "พบรหัสผ่านนี้ใน HIBP" : "ยังไม่พบรหัสผ่านนี้ใน HIBP"}</h2>
        <p className="result-count">
          พบทั้งหมด <strong>{count.toLocaleString("th-TH")}</strong> ครั้ง
        </p>
        {isPwned && <p className="result-note">ควรเปลี่ยนรหัสผ่านนี้ และไม่ใช้ซ้ำกับบริการอื่น</p>}
      </div>
    </section>
  );
}

export default function App() {
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [state, setState] = useState({ status: "idle", count: 0, message: "" });

  async function handleSubmit(event) {
    event.preventDefault();
    if (!password) {
      setState({ status: "error", count: 0, message: "กรุณากรอกรหัสผ่านก่อนตรวจสอบ" });
      return;
    }

    setState({ status: "loading", count: 0, message: "กำลังตรวจสอบกับ HIBP..." });
    try {
      const count = await checkPassword(password);
      setState({ status: "success", count, message: "" });
    } catch (error) {
      setState({
        status: "error",
        count: 0,
        message: error instanceof HibpError ? error.message : "เกิดข้อผิดพลาดที่ไม่คาดคิด",
      });
    }
  }

  return (
    <main className="page-shell">
      <div className="ambient ambient-one" aria-hidden="true" />
      <div className="ambient ambient-two" aria-hidden="true" />
      <div className="content-wrap">
        <header className="site-header">
          <div className="brand-mark" aria-hidden="true">H</div>
          <div>
            <p className="brand-kicker">SECURITY CHECK</p>
            <p className="brand-name">HIBP Password Check</p>
          </div>
        </header>

        <section className="hero" aria-labelledby="page-title">
          <p className="eyebrow">Have I Been Pwned?</p>
          <h1 id="page-title">รหัสผ่านของคุณเคยหลุดหรือยัง</h1>
          <p className="hero-copy">
            ตรวจสอบกับฐานข้อมูลรหัสผ่านที่เคยถูกเปิดเผย โดยไม่ส่งรหัสผ่านหรือ hash เต็มออกจากเครื่อง
          </p>
        </section>

        <section className="checker-card" aria-label="ฟอร์มตรวจสอบรหัสผ่าน">
          <form onSubmit={handleSubmit}>
            <label className="field-label" htmlFor="password">รหัสผ่านที่ต้องการตรวจสอบ</label>
            <div className="input-row">
              <input
                id="password"
                name="password"
                type={showPassword ? "text" : "password"}
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="พิมพ์รหัสผ่านของคุณ"
                autoComplete="off"
                disabled={state.status === "loading"}
              />
              <button
                className="visibility-button"
                type="button"
                onClick={() => setShowPassword((visible) => !visible)}
                aria-label={showPassword ? "ซ่อนรหัสผ่าน" : "แสดงรหัสผ่าน"}
                aria-pressed={showPassword}
              >
                {showPassword ? "ซ่อน" : "แสดง"}
              </button>
            </div>
            <p className="field-hint">แนะนำให้ใช้รหัสผ่านตัวอย่างขณะสาธิต ห้ามใช้รหัสผ่านจริงในการอัดวิดีโอ</p>
            <button className="submit-button" type="submit" disabled={state.status === "loading"}>
              {state.status === "loading" ? "กำลังตรวจสอบ..." : "ตรวจสอบรหัสผ่าน"}
              <span aria-hidden="true">→</span>
            </button>
          </form>

          {state.status === "error" && <p className="status-error" role="alert">{state.message}</p>}
          {state.status === "success" && <ResultPanel count={state.count} />}
        </section>

        <section className="privacy-strip" aria-label="วิธีปกป้องความเป็นส่วนตัว">
          <div className="privacy-icon" aria-hidden="true">⌁</div>
          <div>
            <h2>การค้นหาแบบ K-anonymity</h2>
            <p>เราส่งเพียง SHA-1 5 ตัวแรกไปยัง HIBP แล้วเปรียบเทียบส่วนที่เหลือภายในเบราว์เซอร์</p>
          </div>
        </section>

        <footer className="site-footer">
          <span>ข้อมูลจาก Have I Been Pwned</span>
          <a href="https://haveibeenpwned.com/API/v3#SearchingPwnedPasswordsByRange" target="_blank" rel="noreferrer">อ่าน API docs ↗</a>
        </footer>
      </div>
    </main>
  );
}
