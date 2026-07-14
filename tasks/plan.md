# Implementation Plan

1. สร้าง React/Vite shell และ tests สำหรับ hashing, response parsing และ privacy boundary
2. พัฒนา browser HIBP client ด้วย Web Crypto และ Fetch API
3. สร้าง responsive React form พร้อม loading, error, result และ show/hide password
4. เขียน README และ video script สำหรับเว็บ
5. รัน Vitest, Vite production build และตรวจ network boundary

## Risks and Mitigations

- รหัสผ่านรั่วผ่าน network: ส่งเฉพาะ SHA-1 prefix 5 ตัว
- เดาข้อมูลจากขนาด response: ส่ง `Add-Padding: true`
- API/network ใช้งานไม่ได้: ตั้ง timeout และแสดง error แบบไม่เปิดเผยข้อมูลลับ
- response ภายนอกผิดรูปแบบ: validate ก่อนนำ count ไปใช้
- test ไม่เสถียร: unit tests ใช้ fake response แทน network จริง
