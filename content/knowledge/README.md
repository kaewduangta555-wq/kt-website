# Engineering Knowledge Center (/knowledge/)

หน้า /knowledge/ ทั้งหมดสร้างจากไฟล์ในโฟลเดอร์นี้ ห้ามแก้ไฟล์ใน `knowledge/` โดยตรง (ยกเว้น `knowledge.css` และ `knowledge.js`)

## เพิ่มบทความใหม่
1. คัดลอกไฟล์ใน `articles/` มาเป็น `articles/<slug>.html` (slug ภาษาอังกฤษ ตัวเล็ก ขีดกลาง)
2. แก้ front matter (JSON ระหว่างบรรทัด `---`) ให้ครบ: title, seo_title, description, focus_keyword, secondary_keywords, category (ต้องมีใน `site.json`), date, excerpt, cover, faq (อย่างน้อย 5 ข้อ), references และ video (ถ้ามี)
3. เขียนเนื้อหาเป็น HTML ใช้ `<h2>` / `<h3>` และใส่ `{{video}}` 1 ครั้งตรงตำแหน่งที่จะฝังคลิป
4. รันคำสั่ง
   ```
   pip install pillow cairocffi        # ครั้งแรกครั้งเดียว
   python3 tools/make_covers.py <slug> # สร้างภาพปก
   python3 tools/build_knowledge.py    # สร้างหน้าเว็บ, search-index.json, อัปเดต sitemap.xml
   ```
5. ตรวจหน้าเว็บแล้ว commit ทั้งไฟล์ต้นฉบับและไฟล์ที่สร้างขึ้น

ระบบรองรับบทความจำนวนมาก: หน้า hub แสดงทีละ 12 บทความ ส่วนการค้นหาและกรองหมวดใช้ `knowledge/search-index.json` (รวมบทความใน /blog/ ด้วย)
