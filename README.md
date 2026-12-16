# בוט שיעורי בית: Webtop → WhatsApp

הבוט רץ ב-GitHub Actions, נכנס ל-Webtop דרך הזדהות משרד החינוך, ושולח לקבוצת WhatsApp מטלות חדשות עם הקבצים המצורפים.

- **בדיקות:** 12:00 ו-13:30 (שעון ישראל), א'–ו'.
- **ב-14:00:** אם לא נשלחה מטלה באותו יום, נשלחת ההודעה "אין שיעורי בית להיום".
- **מצב:** מה שכבר נשלח נשמר ב-`state.json`, ולכן אף מטלה לא נשלחת פעמיים.

## הגדרה חד-פעמית

### 1. Green API (חיבור WhatsApp)
1. נרשמים ב-https://console.green-api.com, ואז **Create instance**, ובוחרים **Developer** (חינם).
2. בטלפון: WhatsApp → הגדרות → מכשירים מקושרים → קישור מכשיר, וסורקים את ה-QR שבקונסול.
3. מעתיקים מהקונסול 4 ערכים: `idInstance`, `apiTokenInstance`, `apiUrl`, `mediaUrl`.

### 2. Secrets ב-GitHub
ב-repo נכנסים ל-**Settings → Secrets and variables → Actions → New repository secret** ומוסיפים:

| שם | ערך |
|---|---|
| `MOE_USERNAME` | קוד משתמש של משרד החינוך |
| `MOE_PASSWORD` | סיסמה |
| `GREEN_API_INSTANCE` | idInstance |
| `GREEN_API_TOKEN` | apiTokenInstance |
| `GREEN_API_URL` | apiUrl (למשל `https://7105.api.greenapi.com`) |
| `GREEN_API_MEDIA_URL` | mediaUrl (למשל `https://7105.media.greenapi.com`) |

### 3. מזהה הקבוצה
1. **Actions → homework → Run workflow**, בוחרים `list-groups` ומריצים.
2. בלוג מחפשים את השורה עם שם הקבוצה ומעתיקים את המזהה שמסתיים ב-`@g.us`.
3. מוסיפים אותו כ-Secret בשם `WA_GROUP_ID`.

### 4. בדיקה
- **`test-message`:** שולח הודעת בדיקה לקבוצה.
- **`discover`:** מתחבר ל-Webtop ומדפיס את המטלות שמצא (בלי לשלוח). הקבצים הגולמיים נשמרים כ-artifact בשם `debug-...`.
- **`force-check`:** בדיקה ושליחה אמיתית עכשיו.

## תקלות
- **הרצה שנכשלה:** GitHub שולח מייל. ההתחברות נכשלה? ב-artifact יש צילום מסך (`login_fail.png`).
- **WhatsApp התנתק:** הלוג יראה `state=notAuthorized`. סורקים QR מחדש בקונסול של Green API.


## הרצה על שרת בישראל (Oracle Cloud Always Free, אזור ירושלים)

GitHub Actions נחסם על ידי Webtop (403 מ-CloudFront), ולכן הבוט רץ על VM קטן בישראל:

```bash
git clone https://github.com/danpar318-source/webtop-homework-bot && cd webtop-homework-bot
bash deploy/setup.sh                 # התקנה
nano ~/.homework-bot.env             # למלא את הסודות
bash deploy/install-cron.sh          # תזמון אוטומטי
bash deploy/run.sh --discover        # בדיקה ידנית (לא שולח כלום)
```
לוג: `~/homework-bot.log`. מצב: `~/homework-state.json`.


### הרצה על המחשב האישי (Windows)
```powershell
git clone https://github.com/danpar318-source/webtop-homework-bot; cd webtop-homework-bot
powershell -ExecutionPolicy Bypass -File deploy\windows\setup.ps1
powershell -ExecutionPolicy Bypass -File deploy\windows\run.ps1 --discover   # בדיקה, לא שולח כלום
```
משימה מתוזמנת `WebtopHomeworkBot` רצה א'–ו' בין 12:00 ל-14:20, כל 10 דקות, וכשהמחשב דלוק והמשתמש מחובר. הלוג: `%USERPROFILE%\homework-bot.log`.
