# HIBP Pwned Password Checker

เว็บ React สำหรับตรวจสอบว่ารหัสผ่านเคยปรากฏในฐานข้อมูล Pwned Passwords ของ [Have I Been Pwned](https://haveibeenpwned.com/Passwords) หรือไม่ พร้อมแสดงจำนวนครั้งที่พบ โดยใช้ K-anonymity เพื่อไม่ส่งรหัสผ่านหรือ SHA-1 เต็มออกจากเครื่อง เว็บนี้ไม่ต้องใช้ Python

## สิ่งที่ต้องมี

- Node.js 20 ขึ้นไป
- อินเทอร์เน็ตสำหรับเชื่อมต่อ `https://api.pwnedpasswords.com`
- ไม่ต้องใช้ HIBP API key

## วิธีรัน

ติดตั้ง dependencies และเปิด development server:

```powershell
npm install
npm run dev
```

จากนั้นเปิด URL ที่ Vite แสดงใน terminal (ปกติคือ `http://localhost:5173`) โปรแกรมจะแสดงผลหนึ่งในสองแบบ:

หน้าเว็บมีปุ่มแสดง/ซ่อนรหัสผ่าน สำหรับการอัดวิดีโอให้เปิดปุ่ม “แสดง” แล้วใช้รหัสผ่านตัวอย่างเท่านั้น

ไม่ควรใช้การแสดงรหัสผ่านกับรหัสผ่านจริง เพราะรหัสผ่านจะปรากฏบนหน้าจอ

```text
ผลการตรวจสอบ:
พบรหัสผ่านนี้ใน HIBP: ใช่
จำนวนครั้งที่พบ: <จำนวนล่าสุด> ครั้ง
```

หรือ

```text
ผลการตรวจสอบ:
ไม่พบรหัสผ่านนี้ใน HIBP
จำนวนครั้งที่พบ: 0 ครั้ง
```

> ผล “ไม่พบ” ไม่ได้แปลว่ารหัสผ่านปลอดภัยแน่นอน เพียงแปลว่ายังไม่พบในข้อมูลของ HIBP ควรใช้รหัสผ่านยาว ไม่ซ้ำกับบริการอื่น และเปิด MFA

## K-anonymity ทำงานอย่างไร

ตัวอย่างเมื่อผู้ใช้กรอกรหัสผ่าน `password` (เป็นรหัสตัวอย่างที่ไม่ควรนำไปใช้จริง):

1. โปรแกรมเข้ารหัสข้อความเป็น UTF-8 และคำนวณ SHA-1 ได้ `5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8`
2. แบ่งเป็น prefix 5 ตัวแรก `5BAA6` กับ suffix ที่เหลือ
3. ส่งเฉพาะ prefix ไปยัง `GET https://api.pwnedpasswords.com/range/5BAA6`
4. HIBP ส่ง suffix หลายร้อยรายการที่ขึ้นต้นด้วย prefix เดียวกันกลับมาในรูป `SUFFIX:COUNT`
5. โปรแกรมเปรียบเทียบ suffix ภายในเครื่อง ถ้าตรงกันจะคืน `COUNT`; ถ้าไม่ตรงเลยจะคืน `0`

ดังนั้น HIBP ไม่ได้รับรหัสผ่านและไม่เห็น SHA-1 เต็ม อย่างไรก็ตาม SHA-1 ในงานนี้ใช้เพื่อค้นหาตาม protocol ของ HIBP เท่านั้น ไม่ใช่วิธีที่เหมาะสมสำหรับเก็บรหัสผ่านในระบบจริง

## รายละเอียดโปรแกรม React

ไฟล์หลักของเว็บอยู่ใน `src/`:

- `src/App.jsx` จัดการฟอร์ม สถานะ loading/error/result และปุ่มแสดง/ซ่อนรหัสผ่าน
- `src/api.js` คำนวณ SHA-1, เรียก HIBP range API ด้วย Axios และตรวจ response
- `src/styles.css` ออกแบบหน้า responsive และ accessible
- `src/api.test.js` ทดสอบ logic/API boundary โดยไม่เรียก network จริง

`Add-Padding: true` ทำให้ response มีขนาดใกล้เคียงกัน (ประมาณ 800–1,000 รายการ) เพื่อลดโอกาสเดา prefix จากขนาด response โดยรายการ padding จะมี count เป็น 0

## การทดสอบและ build

Unit tests ไม่เรียก HIBP จริง จึงทำซ้ำได้และไม่ส่งข้อมูลทดสอบออกจากเครื่อง:

```powershell
npm test
npm run build
```

Tests ตรวจสอบ SHA-1/UTF-8, การแยก prefix, ผลพบและไม่พบ, padding, response ผิดรูปแบบ, HTTP headers/timeout และยืนยันว่า Axios ส่งเพียง prefix 5 ตัว

## ความปลอดภัยและข้อจำกัด

- ค่าเริ่มต้นซ่อนรหัสผ่านในช่อง input และไม่บันทึก/ไม่ log รหัสผ่านหรือ hash
- browser ส่งเพียง SHA-1 prefix 5 ตัวไปยัง HIBP
- URL ถูกกำหนดตายตัวและ prefix ต้องเป็นเลขฐาน 16 จำนวน 5 ตัว
- ตรวจ response ก่อนนำมาใช้และจำกัด response ที่ยอมรับไม่เกิน 100 KB
- network error แสดงข้อความทั่วไป ไม่เปิดเผย stack trace
- ผู้ใช้ควรปิดปุ่มแสดงรหัสผ่านหลัง demo และไม่ใช้รหัสผ่านจริงในการอัดวิดีโอ
- ระหว่างอัดวิดีโอให้ใช้รหัสผ่านสาธิตเท่านั้น ห้ามใช้รหัสผ่านจริง

## เอกสารอ้างอิงทางการ

- [HIBP API: Pwned Passwords และ K-anonymity](https://haveibeenpwned.com/API/v3#SearchingPwnedPasswordsByRange)
- [HIBP API: response padding](https://haveibeenpwned.com/API/v3#PwnedPasswordsPadding)
- [HIBP API: User-Agent](https://haveibeenpwned.com/API/v3#UserAgent)
- [Axios request configuration](https://axios-http.com/docs/req_config)
- [React documentation](https://react.dev/)
- [Vite documentation](https://vite.dev/guide/)

## การอัดวิดีโอส่งงาน

ใช้ลำดับและบทพูดที่เตรียมไว้ใน [VIDEO_SCRIPT.md](VIDEO_SCRIPT.md) ซึ่งปรับเป็น React แล้วและครอบคลุมทั้งข้อ 2.1 อธิบายโปรแกรม และข้อ 2.2 สาธิตผลพบ/ไม่พบตามโจทย์

ไฟล์ `pwned_password_checker.py` และ `tests/` เป็น CLI รุ่นก่อนหน้า ไม่จำเป็นต่อการรันเว็บ React
