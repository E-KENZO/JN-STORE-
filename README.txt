JN TOP UP WEBSITE — ONE FOLDER EDITION

All project files are placed directly inside this one folder.
No templates/ or static/ subfolders are included in the ZIP.

Run locally:
1. pip install -r requirements.txt
2. Set SECRET_KEY and ADMIN_PASSWORD environment variables.
3. python app.py
4. Open http://127.0.0.1:5000

Optional environment variable:
QR_IMAGE_URL=https://res.cloudinary.com/fdvap2mv/image/upload/f_auto,q_auto/2263

Important:
- Replace the default secret and admin password before deployment.
- Admin checks payment screenshots manually; KHQR is not automatically verified.
- The app creates a receipts folder at runtime for uploaded screenshots.
- Use persistent storage and HTTPS when deploying publicly.
