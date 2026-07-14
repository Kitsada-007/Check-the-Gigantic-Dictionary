# Task List

- [x] เขียน tests สำหรับ React HIBP client, SHA-1, prefix/suffix และ response parsing
  - Acceptance: tests ระบุผลลัพธ์เมื่อพบ ไม่พบ และ response เสีย
  - Verify: `npm test`
  - Files: `src/api.test.js`
- [x] พัฒนา React HIBP client และหน้าเว็บ
  - Acceptance: ส่งเฉพาะ prefix 5 ตัวพร้อม padding และคืน count ถูกต้อง
  - Verify: `npm test` และ `npm run build`
  - Files: `src/api.js`, `src/App.jsx`, `src/styles.css`
- [x] เพิ่มเอกสารและแนวทางวิดีโอ React
  - Acceptance: ใช้งานเว็บได้ตามโจทย์และ README ครบทั้ง code explanation/demo
  - Verify: `npm run dev` และ manual browser demo
  - Files: `README.md`, `VIDEO_SCRIPT.md`, `SPEC.md`
