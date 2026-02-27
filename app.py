# import io
# import re
# import json
# import datetime
# from flask import Flask, request, jsonify, render_template, send_file, abort
# from flask_cors import CORS
# from pymongo import MongoClient
# from gridfs import GridFS
# from bson import ObjectId
# import pandas as pd
# from werkzeug.utils import secure_filename

# # --------------------------
# # Configuration
# # --------------------------
# MONGO_URI = "mongodb://localhost:27017/"
# DB_NAME = "extracta_db"

# app = Flask(__name__, static_folder="static", template_folder="templates")
# CORS(app)

# client = MongoClient(MONGO_URI)
# db = client[DB_NAME]
# apis_coll = db["apis"]
# fs = GridFS(db)
# history_coll=db["history"]
# ALLOWED_EXT = {"json", "csv", "xls", "xlsx", "pdf"}

# # --------------------------
# # Helpers
# # --------------------------
# def slugify(name: str) -> str:
#     name = (name or "").strip().lower()
#     name = re.sub(r'[^a-z0-9_\-]+', '-', name)
#     name = re.sub(r'[-]+', '-', name).strip('-')
#     return name or "api"

# def serialize_doc(doc):
#     """Convert ObjectId and datetime to JSON serializable"""
#     d = dict(doc)
#     for k, v in d.items():
#         if isinstance(v, ObjectId):
#             d[k] = str(v)
#         elif isinstance(v, datetime.datetime):
#             d[k] = v.isoformat()
#     return d

# # --------------------------
# # Routes
# # --------------------------
# @app.route("/api")
# def index():
#     return render_template("api_creation.html", base_url=request.host_url.rstrip("/"))

# @app.route("/create_api", methods=["POST"])
# def create_api():
#     username = (request.form.get("username") or "").strip()
#     api_name = (request.form.get("api_name") or "").strip()
#     description = (request.form.get("description") or "").strip()
#     json_text = request.form.get("json_text", None)
#     uploaded = request.files.get("file", None)

#     if not username or not api_name:
#         return jsonify({"ok": False, "error": "username & api_name required"}), 400

#     safe_name = slugify(api_name)
#     if apis_coll.find_one({"name": safe_name, "username": username}):
#         return jsonify({"ok": False, "error": f"API '{safe_name}' already exists for user {username}."}), 409

#     created_at = datetime.datetime.utcnow()

#     # Case A: raw JSON
#     if json_text and json_text.strip():
#         try:
#             parsed = json.loads(json_text)
#             docs = [parsed] if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else None
#             if docs is None: return jsonify({"ok": False, "error": "JSON must be object or array"}), 400
#             meta = {"username": username, "name": safe_name, "display_name": api_name, "kind": "json",
#                     "desc": description, "created_at": created_at}
#             apis_coll.insert_one(meta)
#             coll = db[f"api_{safe_name}"]
#             coll.insert_many(docs if docs else [{"_empty": True}])
#             api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
#             return jsonify({"ok": True, "api_url": api_url, "meta": serialize_doc(meta)}), 201
#         except Exception as e:
#             return jsonify({"ok": False, "error": f"Invalid JSON: {e}"}), 400

#     # Case B: file upload
#     if uploaded and uploaded.filename:
#         filename = secure_filename(uploaded.filename)
#         ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
#         if ext not in ALLOWED_EXT:
#             return jsonify({"ok": False, "error": f"Unsupported file type: {ext}"}), 400
#         file_bytes = uploaded.read()

#         try:
#             if ext in ("csv", "xls", "xlsx"):
#                 uploaded.stream.seek(0)
#                 if ext == "csv":
#                     df = pd.read_csv(io.BytesIO(file_bytes))
#                 else:
#                     df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=0)
#                 records = df.fillna("").to_dict(orient="records")
#                 kind = "table"

#             elif ext == "json":
#                 parsed = json.loads(file_bytes.decode("utf-8"))
#                 records = [parsed] if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else None
#                 if records is None: return jsonify({"ok": False, "error": "JSON file must contain object or array"}), 400
#                 kind = "json-file"

#             elif ext == "pdf":
#                 file_id = fs.put(file_bytes, filename=filename, contentType="application/pdf")
#                 meta = {"username": username, "name": safe_name, "display_name": api_name,
#                         "kind": "pdf", "desc": description, "filename": filename,
#                         "file_id": str(file_id), "created_at": created_at}
#                 apis_coll.insert_one(meta)
#                 api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
#                 file_url = request.host_url.rstrip("/") + f"/files/{str(file_id)}"
#                 return jsonify({"ok": True, "api_url": api_url, "file_url": file_url, "meta": serialize_doc(meta)}), 201

#             else:
#                 return jsonify({"ok": False, "error": "Unsupported file type"}), 400

#             # store table or json-file
#             meta = {"username": username, "name": safe_name, "display_name": api_name,
#                     "kind": kind, "desc": description, "filename": filename,
#                     "created_at": created_at}
#             apis_coll.insert_one(meta)
#             coll = db[f"api_{safe_name}"]
#             coll.insert_many(records if records else [{"_empty": True}])
#             api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
#             return jsonify({"ok": True, "api_url": api_url, "meta": serialize_doc(meta)}), 201

#         except Exception as e:
#             return jsonify({"ok": False, "error": f"Failed to process file: {e}"}), 500

#     return jsonify({"ok": False, "error": "No data provided. Upload a file or paste JSON."}), 400

# @app.route("/list_apis", methods=["GET"])
# def list_apis():
#     username = request.args.get("username", "").strip()
#     if not username: return jsonify({"ok": False, "error": "username required"}), 400
#     apis = [serialize_doc(doc) for doc in apis_coll.find({"username": username})]
#     return jsonify({"ok": True, "apis": apis}), 200

# @app.route("/delete_api", methods=["POST"])
# def delete_api():
#     data = request.json or {}
#     username = (data.get("username") or "").strip()
#     api_name = (data.get("api_name") or "").strip()
#     if not username or not api_name: return jsonify({"ok": False, "error": "username & api_name required"}), 400

#     safe_name = slugify(api_name)
#     api = apis_coll.find_one({"username": username, "name": safe_name})
#     if not api: return jsonify({"ok": False, "error": "API not found"}), 404

#     try:
#         # remove GridFS file if PDF
#         if api.get("kind") == "pdf" and api.get("file_id"):
#             fs.delete(ObjectId(api["file_id"]))

#         # drop collection if exists
#         coll_name = f"api_{safe_name}"
#         if coll_name in db.list_collection_names():
#             db.drop_collection(coll_name)

#         # delete metadata
#         apis_coll.delete_one({"username": username, "name": safe_name})
#         return jsonify({"ok": True}), 200
#     except Exception as e:
#         return jsonify({"ok": False, "error": str(e)}), 500

# @app.route("/api/<name>", methods=["GET"])
# def serve_api(name):
#     safe_name = slugify(name)
#     api = apis_coll.find_one({"name": safe_name})
#     if not api:
#         return jsonify({"ok": False, "error": "API not found"}), 404

#     kind = api.get("kind")
#     if kind in ("json", "json-file", "table"):
#         coll = db[f"api_{safe_name}"]
#         docs = list(coll.find({}, {"_id": False}).limit(10000))
#         return jsonify({"ok": True, "name": safe_name, "kind": kind, "data": docs})
#     elif kind == "pdf":
#         file_id = api.get("file_id")
#         if not file_id:
#             return jsonify({"ok": False, "error": "File not available"}), 404
#         file_url = request.host_url.rstrip("/") + f"/files/{file_id}"
#         return jsonify({"ok": True, "name": safe_name, "kind": "pdf", "file_url": file_url})
#     else:
#         return jsonify({"ok": False, "error": "Unsupported API kind"}), 400

# @app.route("/files/<file_id>", methods=["GET"])
# def serve_file(file_id):
#     try:
#         f = fs.get(ObjectId(file_id))
#         return send_file(io.BytesIO(f.read()), download_name=f.filename, mimetype=f.content_type)
#     except Exception:
#         abort(404)

# # --------------------------
# # Run
# # --------------------------
# if __name__ == "__main__":
#     print("Starting Extracta API Creator on http://0.0.0.0:5000")
#     app.run(debug=True, host="0.0.0.0", port=5000)

# # backend/app.py
# import os
# import re
# import shutil
# import zipfile
# import uuid
# import time
# import io
# import traceback
# from urllib.parse import urljoin, urlparse

# from flask import Flask, request, jsonify, send_file, send_from_directory, abort
# from flask_cors import CORS
# from bs4 import BeautifulSoup
# import requests
# import pandas as pd

# # Playwright
# from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# # Selenium
# from selenium import webdriver
# from selenium.webdriver.chrome.options import Options


# app = Flask(__name__, static_folder=None)
# CORS(app)

# # ------------------- Extractor (Playwright + BeautifulSoup) -------------------
# @app.route("/clone",)
# def clone():
#     return render_template("Cloning.html")

# @app.route("/Extracta_Page",)
# def Extract():
#     return render_template("Extracta.html")



# def render_page_html(url, timeout=15000):
#     """Render page with Playwright, fallback to requests"""
#     try:
#         with sync_playwright() as p:
#             browser = p.chromium.launch(headless=True)
#             context = browser.new_context()
#             page = context.new_page()
#             page.goto(url, timeout=timeout)
#             try:
#                 page.wait_for_load_state("networkidle", timeout=3000)
#             except PlaywrightTimeoutError:
#                 pass
#             html = page.content()
#             browser.close()
#             return html
#     except Exception as e:
#         print("Playwright failed, fallback to requests:", str(e))
#         headers = {
#             "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"
#         }
#         r = requests.get(url, headers=headers, timeout=10)
#         return r.text


# def normalize_src(src, base_url):
#     return urljoin(base_url, src) if src else None


# def extract_from_html(base_url, html, mode, selector, sub_tag=None):
#     """Extract texts, images, videos, links"""
#     soup = BeautifulSoup(html, "lxml")
#     text_items, images, videos, links = [], [], [], []

#     def handle_element(el):
#         txt = el.get_text(strip=True)
#         if txt:
#             text_items.append(txt)
#         if el.name == "img":
#             src = normalize_src(el.get("src") or el.get("data-src"), base_url)
#             if src:
#                 images.append(src)
#         for img in el.find_all("img"):
#             src = normalize_src(img.get("src") or img.get("data-src"), base_url)
#             if src:
#                 images.append(src)
#         if el.name in ("video", "source"):
#             src = normalize_src(el.get("src"), base_url)
#             if src:
#                 videos.append(src)
#         for v in el.find_all("video"):
#             if v.get("src"):
#                 videos.append(normalize_src(v.get("src"), base_url))
#             for s in v.find_all("source"):
#                 if s.get("src"):
#                     videos.append(normalize_src(s.get("src"), base_url))
#         for a in el.find_all("a", href=True):
#             links.append(normalize_src(a["href"], base_url))

#     # select elements
#     elements = []
#     mode = (mode or "css").lower()
#     if mode == "id":
#         el = soup.find(id=selector)
#         elements = [el] if el else []
#     elif mode == "class":
#         elements = soup.find_all(class_=selector)
#     elif mode == "name":
#         elements = soup.find_all(attrs={"name": selector})
#     elif mode == "attr":
#         elements = soup.find_all(attrs={selector: True})
#     elif mode == "tag":
#         elements = soup.find_all(selector)
#     elif mode == "css":
#         try:
#             elements = soup.select(selector)
#         except Exception:
#             elements = []

#     final_elements = []
#     if sub_tag and elements:
#         for el in elements:
#             final_elements.extend(el.find_all(sub_tag))
#     else:
#         final_elements = elements

#     if not final_elements and not selector:
#         for p in soup.find_all("p"):
#             text_items.append(p.get_text(strip=True))
#         for img in soup.find_all("img"):
#             src = normalize_src(img.get("src") or img.get("data-src"), base_url)
#             if src:
#                 images.append(src)

#     for el in final_elements:
#         handle_element(el)

#     def dedupe(seq):
#         seen, out = set(), []
#         for x in seq:
#             if x and x not in seen:
#                 seen.add(x)
#                 out.append(x)
#         return out

#     return {
#         "text_items": dedupe(text_items),
#         "images": dedupe(images),
#         "videos": dedupe(videos),
#         "links": dedupe(links),
#         "raw_count": len(final_elements),
#     }

# @app.route("/history")
# def history():
#     return render_template("history.html")


# @app.route("/get_history/<username>", methods=["GET"])
# def get_history(username):
#     docs = list(history_coll.find({"username": username}))
#     for d in docs:
#         d["_id"] = str(d["_id"])
#         d["timestamp"] = d["timestamp"].isoformat()
#     return jsonify(docs)

# # Delete specific history
# @app.route("/delete_history", methods=["POST"])
# def delete_history():
#     data = request.json
#     _id = data.get("_id")
#     if not _id:
#         return jsonify({"error": "_id required"}), 400
#     history_coll.delete_one({"_id": ObjectId(_id)})
#     return jsonify({"ok": True})

# # Delete all history for user
# @app.route("/delete_all_history/<username>", methods=["DELETE"])
# def delete_all_history(username):
#     history_coll.delete_many({"username": username})
#     return jsonify({"ok": True})


# @app.route("/extract", methods=["POST"])
# def extract():
#     try:
#         payload = request.get_json(force=True)
#         url = payload.get("url")
#         # username = payload.get("username", "").strip()  # get username
#         mode = payload.get("mode") or "css"
#         selector = payload.get("selector", "")
#         sub_tag = payload.get("subTag")
#         username="swapnil"
#         if not url:
#             return jsonify({"error": "url required"}), 400
#         if not username:
#             return jsonify({"error": "username required"}), 400

#         # render HTML and extract data
#         html = render_page_html(url)
#         result = extract_from_html(url, html, mode, selector, sub_tag)

#         # Save to history collection with counter
#         history_coll = db["history"]

#         existing = history_coll.find_one({"username": username, "url": url})
#         if existing:
#             counter = existing.get("counter", 1) + 1
#             history_coll.update_one(
#                 {"_id": existing["_id"]},
#                 {"$set": {"mode": mode, "selector": selector, "sub_tag": sub_tag, "timestamp": datetime.datetime.utcnow()},
#                  "$inc": {"counter": 1}}
#             )
#         else:
#             history_doc = {
#                 "username": username,
#                 "url": url,
#                 "mode": mode,
#                 "selector": selector,
#                 "sub_tag": sub_tag,
#                 "timestamp": datetime.datetime.utcnow(),
#                 "counter": 1
#             }
#             history_coll.insert_one(history_doc)

#         return jsonify(result)
#     except Exception as e:
#         import traceback
#         traceback.print_exc()
#         return jsonify({"error": str(e)}), 500




# @app.route("/download/<fmt>", methods=["POST"])
# def download(fmt):
#     try:
#         payload = request.get_json(force=True)
#         url = payload.get("url")
#         mode = payload.get("mode") or "css"
#         selector = payload.get("selector", "")
#         sub_tag = payload.get("subTag")
#         if not url:
#             return jsonify({"error": "url required"}), 400

#         html = render_page_html(url)
#         res = extract_from_html(url, html, mode, selector, sub_tag)

#         rows = []
#         max_len = max(len(res["text_items"]), len(res["images"]), len(res["videos"]), len(res["links"]))
#         for i in range(max_len):
#             rows.append({
#                 "text": res["text_items"][i] if i < len(res["text_items"]) else "",
#                 "image": res["images"][i] if i < len(res["images"]) else "",
#                 "video": res["videos"][i] if i < len(res["videos"]) else "",
#                 "link": res["links"][i] if i < len(res["links"]) else "",
#             })

#         df = pd.DataFrame(rows)
#         buf = io.BytesIO()
#         filename = f"extracted.{fmt}"

#         if fmt == "csv":
#             df.to_csv(buf, index=False)
#             buf.seek(0)
#             return send_file(buf, mimetype="text/csv", as_attachment=True, download_name=filename)
#         elif fmt == "json":
#             return jsonify(df.to_dict(orient="records"))
#         elif fmt == "txt":
#             txt = "\n".join(
#                 f"Text: {r['text']}\nImage: {r['image']}\nVideo: {r['video']}\nLink: {r['link']}\n---"
#                 for r in rows
#             )
#             buf.write(txt.encode("utf-8"))
#             buf.seek(0)
#             return send_file(buf, mimetype="text/plain", as_attachment=True, download_name=filename)
#         elif fmt == "xlsx":
#             with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
#                 df.to_excel(writer, index=False, sheet_name="Extracted")
#             buf.seek(0)
#             return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
#                              as_attachment=True, download_name=filename)
#         else:
#             return jsonify({"error": "unsupported format"}), 400
#     except Exception as e:
#         traceback.print_exc()
#         return jsonify({"error": str(e)}), 500


# # ------------------- Site Cloner (Selenium + BeautifulSoup) -------------------

# OUTPUT_ROOT = os.path.join(os.path.dirname(__file__), "outputs")
# os.makedirs(OUTPUT_ROOT, exist_ok=True)

# def sanitize_url_to_foldername(url):
#     try:
#         domain = urlparse(url).netloc
#         return re.sub(r'[\\/*?:"<>|]', "", domain)
#     except Exception:
#         return "cloned_site"


# def create_directory(path):
#     os.makedirs(path, exist_ok=True)


# def get_filename_from_url(url):
#     path = urlparse(url).path
#     return os.path.basename(path) if path else "index.html"


# def download_file(session, url, save_path):
#     try:
#         r = session.get(url, stream=True)
#         if r.status_code == 200:
#             os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
#             with open(save_path, 'wb') as f:
#                 for chunk in r.iter_content(chunk_size=8192):
#                     if chunk:
#                         f.write(chunk)
#         return r.status_code
#     except requests.exceptions.RequestException as e:
#         print(f"  [WARNING] Failed to download {url}: {e}")
#         return None


# def run_cloner(base_url, work_dir):
#     project_folder = work_dir
#     create_directory(project_folder)

#     chrome_options = Options()
#     chrome_options.add_argument("--headless=new")
#     chrome_options.add_argument("--no-sandbox")
#     chrome_options.add_argument("--disable-dev-shm-usage")

#     driver = webdriver.Chrome(options=chrome_options)
#     try:
#         driver.get(base_url)
#         time.sleep(2)
#         last_height = driver.execute_script("return document.body.scrollHeight")
#         while True:
#             driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
#             time.sleep(1.2)
#             new_height = driver.execute_script("return document.body.scrollHeight")
#             if new_height == last_height:
#                 break
#             last_height = new_height
#         html_content = driver.page_source
#     finally:
#         try:
#             driver.quit()
#         except Exception:
#             pass

#     soup = BeautifulSoup(html_content, 'lxml')
#     for folder in ['css', 'js', 'img', 'fonts']:
#         create_directory(os.path.join(project_folder, folder))

#     session = requests.Session()
#     session.headers.update({'User-Agent': 'Mozilla/5.0'})

#     # download css
#     for link in soup.find_all('link', rel='stylesheet'):
#         if link.has_attr('href') and not link['href'].startswith('data:'):
#             css_url = urljoin(base_url, link['href'])
#             css_filename = get_filename_from_url(css_url)
#             css_save_path = os.path.join(project_folder, 'css', css_filename)
#             download_file(session, css_url, css_save_path)
#             link['href'] = f"css/{css_filename}"

#     # download img/js
#     for tag in soup.find_all(['img', 'script']):
#         src = tag.get('src') or tag.get('data-src')
#         if not src or src.startswith('data:'):
#             continue
#         asset_url = urljoin(base_url, src)
#         asset_filename = get_filename_from_url(asset_url)
#         folder = 'js' if tag.name == 'script' else 'img'
#         asset_save_path = os.path.join(project_folder, folder, asset_filename)
#         download_file(session, asset_url, asset_save_path)
#         tag['src'] = f"{folder}/{asset_filename}"

#     # remove scripts
#     for s in soup.find_all('script'):
#         s.decompose()

#     final_html_path = os.path.join(project_folder, "CLONE.html")
#     with open(final_html_path, "w", encoding="utf-8") as f:
#         f.write(str(soup))

#     return project_folder


# @app.route("/clone", methods=["POST"])
# def clone_endpoint():
#     data = request.get_json() or {}
#     url = (data.get("url") or "").strip()
#     if not url:
#         return jsonify({"error": "No URL provided"}), 400

#     uid = uuid.uuid4().hex
#     safe_name = sanitize_url_to_foldername(url)
#     work_dir_name = f"{safe_name}_{uid}"
#     work_dir = os.path.join(OUTPUT_ROOT, work_dir_name)

#     try:
#         project_path = run_cloner(url, work_dir)
#     except Exception as e:
#         try:
#             shutil.rmtree(work_dir)
#         except Exception:
#             pass
#         return jsonify({"error": f"Cloning failed: {str(e)}"}), 500

#     zip_filename = f"{work_dir_name}.zip"
#     zip_path = os.path.join(OUTPUT_ROOT, zip_filename)
#     try:
#         with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
#             for root, _, files in os.walk(project_path):
#                 for file in files:
#                     abs_path = os.path.join(root, file)
#                     rel_path = os.path.relpath(abs_path, project_path)
#                     zf.write(abs_path, arcname=os.path.join(safe_name, rel_path))
#     except Exception as e:
#         return jsonify({"error": f"Failed to create zip: {str(e)}"}), 500

#     return jsonify({"download_url": f"/download/{zip_filename}"}), 200


# @app.route("/download/<path:filename>", methods=["GET"])
# def download_file_route(filename):
#     file_path = os.path.join(OUTPUT_ROOT, filename)
#     if not os.path.isfile(file_path):
#         abort(404)
#     return send_from_directory(OUTPUT_ROOT, filename, as_attachment=True)


# from flask import Flask, request, jsonify, render_template, session, redirect, url_for
# from flask_cors import CORS
# from pymongo import MongoClient
# from werkzeug.security import generate_password_hash, check_password_hash
# import datetime

# app = Flask(__name__, template_folder="templates", static_folder="static")
# CORS(app)
# app.secret_key = "extracta_super_secret_key"  # Needed for sessions

# # MongoDB setup
# client = MongoClient("mongodb://localhost:27017/")
# db = client["extracta_db"]
# users_coll = db["users"]

# # -------------------------------
# # Routes
# # -------------------------------

# @app.route("/")
# def index():
#     # If logged in, redirect to dashboard
#     if "username" in session:
#         return redirect(url_for("dashboard"))
#     return render_template("signup_login.html")

# @app.route("/signup", methods=["POST"])
# def signup():
#     data = request.json or {}
#     username = (data.get("username") or "").strip()
#     email = (data.get("email") or "").strip()
#     password = data.get("password")
    
#     if not username or not email or not password:
#         return jsonify({"ok": False, "error": "All fields are required"}), 400

#     # Check if user/email exists
#     if users_coll.find_one({"$or":[{"username": username},{"email": email}]}):
#         return jsonify({"ok": False, "error": "Username or email already exists"}), 409

#     hashed_pw = generate_password_hash(password)
#     users_coll.insert_one({
#         "username": username,
#         "email": email,
#         "password": hashed_pw,
#         "created_at": datetime.datetime.utcnow()
#     })

#     return jsonify({"ok": True, "message": "Signup successful"}), 201

# @app.route("/login", methods=["POST"])
# def login():
#     data = request.json or {}
#     identifier = (data.get("identifier") or "").strip()  # username or email
#     password = data.get("password")
#     if not identifier or not password:
#         return jsonify({"ok": False, "error": "All fields are required"}), 400

#     user = users_coll.find_one({"$or":[{"username": identifier},{"email": identifier}]})
#     if not user or not check_password_hash(user["password"], password):
#         return jsonify({"ok": False, "error": "Invalid credentials"}), 401

#     # Set session
#     session["username"] = user["username"]
#     session["email"] = user["email"]

#     return jsonify({"ok": True, "username": user["username"], "email": user["email"]}), 200

# @app.route("/dashboard")
# def dashboard():
#     if "username" not in session:
#         return redirect(url_for("index"))
#     return render_template(
#         "dashboard.html",
#         username=session["username"],
#         email=session["email"]
#     )


# @app.route("/logout")
# def logout():
#     session.clear()
#     return redirect(url_for("index"))

# @app.route("/Graph")
# def Graph():
#     return render_template("Graph.html")


# if __name__ == "__main__":
#     app.run(debug=True, port=5000)

    

import io
import os
import re
import json
import uuid
import time
import shutil
import zipfile
import datetime
import traceback
from urllib.parse import urljoin, urlparse

import pandas as pd
import requests
from bs4 import BeautifulSoup
from flask import (
    Flask, request, jsonify, render_template, send_file, send_from_directory,
    abort, session, redirect, url_for
)
from flask_cors import CORS
from pymongo import MongoClient
from gridfs import GridFS
from bson import ObjectId
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash

# Playwright
from playwright.sync_api import sync_playwright, TimeoutError as PlaywrightTimeoutError

# Selenium
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

# --------------------------
# Configuration
# --------------------------
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "extracta_db"
ALLOWED_EXT = {"json", "csv", "xls", "xlsx", "pdf"}
OUTPUT_ROOT = os.path.join(os.path.dirname(__file__), "outputs")
os.makedirs(OUTPUT_ROOT, exist_ok=True)

app = Flask(__name__, static_folder="static", template_folder="templates")
CORS(app)
app.secret_key = "extracta_super_secret_key"  # Needed for sessions

client = MongoClient(MONGO_URI)
db = client[DB_NAME]
apis_coll = db["apis"]
fs = GridFS(db)
history_coll = db["history"]
users_coll = db["users"]

# --------------------------
# Helpers
# --------------------------
def slugify(name: str) -> str:
    name = (name or "").strip().lower()
    name = re.sub(r'[^a-z0-9_\-]+', '-', name)
    name = re.sub(r'[-]+', '-', name).strip('-')
    return name or "api"

def serialize_doc(doc):
    """Convert ObjectId and datetime to JSON serializable"""
    d = dict(doc)
    for k, v in d.items():
        if isinstance(v, ObjectId):
            d[k] = str(v)
        elif isinstance(v, datetime.datetime):
            d[k] = v.isoformat()
    return d

def normalize_src(src, base_url):
    return urljoin(base_url, src) if src else None

def render_page_html(url, timeout=15000):
    """Render page with Playwright, fallback to requests"""
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            context = browser.new_context()
            page = context.new_page()
            page.goto(url, timeout=timeout)
            try:
                page.wait_for_load_state("networkidle", timeout=3000)
            except PlaywrightTimeoutError:
                pass
            html = page.content()
            browser.close()
            return html
    except Exception as e:
        print("Playwright failed, fallback to requests:", str(e))
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
        r = requests.get(url, headers=headers, timeout=10)
        return r.text

def extract_from_html(base_url, html, mode, selector, sub_tag=None):
    """Extract texts, images, videos, links"""
    soup = BeautifulSoup(html, "lxml")
    text_items, images, videos, links = [], [], [], []

    def handle_element(el):
        txt = el.get_text(strip=True)
        if txt:
            text_items.append(txt)
        if el.name == "img":
            src = normalize_src(el.get("src") or el.get("data-src"), base_url)
            if src:
                images.append(src)
        for img in el.find_all("img"):
            src = normalize_src(img.get("src") or img.get("data-src"), base_url)
            if src:
                images.append(src)
        if el.name in ("video", "source"):
            src = normalize_src(el.get("src"), base_url)
            if src:
                videos.append(src)
        for v in el.find_all("video"):
            if v.get("src"):
                videos.append(normalize_src(v.get("src"), base_url))
            for s in v.find_all("source"):
                if s.get("src"):
                    videos.append(normalize_src(s.get("src"), base_url))
        for a in el.find_all("a", href=True):
            links.append(normalize_src(a["href"], base_url))

    # select elements
    elements = []
    mode = (mode or "css").lower()
    if mode == "id":
        el = soup.find(id=selector)
        elements = [el] if el else []
    elif mode == "class":
        elements = soup.find_all(class_=selector)
    elif mode == "name":
        elements = soup.find_all(attrs={"name": selector})
    elif mode == "attr":
        elements = soup.find_all(attrs={selector: True})
    elif mode == "tag":
        elements = soup.find_all(selector)
    elif mode == "css":
        try:
            elements = soup.select(selector)
        except Exception:
            elements = []

    final_elements = []
    if sub_tag and elements:
        for el in elements:
            final_elements.extend(el.find_all(sub_tag))
    else:
        final_elements = elements

    if not final_elements and not selector:
        for p in soup.find_all("p"):
            text_items.append(p.get_text(strip=True))
        for img in soup.find_all("img"):
            src = normalize_src(img.get("src") or img.get("data-src"), base_url)
            if src:
                images.append(src)

    for el in final_elements:
        handle_element(el)

    def dedupe(seq):
        seen, out = set(), []
        for x in seq:
            if x and x not in seen:
                seen.add(x)
                out.append(x)
        return out

    return {
        "text_items": dedupe(text_items),
        "images": dedupe(images),
        "videos": dedupe(videos),
        "links": dedupe(links),
        "raw_count": len(final_elements),
    }

def sanitize_url_to_foldername(url):
    try:
        domain = urlparse(url).netloc
        return re.sub(r'[\\/*?:"<>|]', "", domain)
    except Exception:
        return "cloned_site"

def create_directory(path):
    os.makedirs(path, exist_ok=True)

def get_filename_from_url(url):
    path = urlparse(url).path
    return os.path.basename(path) if path else "index.html"

def download_file(session, url, save_path):
    try:
        r = session.get(url, stream=True)
        if r.status_code == 200:
            os.makedirs(os.path.dirname(save_path) or ".", exist_ok=True)
            with open(save_path, 'wb') as f:
                for chunk in r.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
        return r.status_code
    except requests.exceptions.RequestException as e:
        print(f"  [WARNING] Failed to download {url}: {e}")
        return None

def run_cloner(base_url, work_dir):
    project_folder = work_dir
    create_directory(project_folder)

    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=chrome_options)
    try:
        driver.get(base_url)
        time.sleep(2)
        last_height = driver.execute_script("return document.body.scrollHeight")
        while True:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(1.2)
            new_height = driver.execute_script("return document.body.scrollHeight")
            if new_height == last_height:
                break
            last_height = new_height
        html_content = driver.page_source
    finally:
        try:
            driver.quit()
        except Exception:
            pass

    soup = BeautifulSoup(html_content, 'lxml')
    for folder in ['css', 'js', 'img', 'fonts']:
        create_directory(os.path.join(project_folder, folder))

    session = requests.Session()
    session.headers.update({'User-Agent': 'Mozilla/5.0'})

    # download css
    for link in soup.find_all('link', rel='stylesheet'):
        if link.has_attr('href') and not link['href'].startswith('data:'):
            css_url = urljoin(base_url, link['href'])
            css_filename = get_filename_from_url(css_url)
            css_save_path = os.path.join(project_folder, 'css', css_filename)
            download_file(session, css_url, css_save_path)
            link['href'] = f"css/{css_filename}"

    # download img/js
    for tag in soup.find_all(['img', 'script']):
        src = tag.get('src') or tag.get('data-src')
        if not src or src.startswith('data:'):
            continue
        asset_url = urljoin(base_url, src)
        asset_filename = get_filename_from_url(asset_url)
        folder = 'js' if tag.name == 'script' else 'img'
        asset_save_path = os.path.join(project_folder, folder, asset_filename)
        download_file(session, asset_url, asset_save_path)
        tag['src'] = f"{folder}/{asset_filename}"

    # remove scripts
    for s in soup.find_all('script'):
        s.decompose()

    final_html_path = os.path.join(project_folder, "CLONE.html")
    with open(final_html_path, "w", encoding="utf-8") as f:
        f.write(str(soup))

    return project_folder

# --------------------------
# Flask Routes
# --------------------------

# --- Pages ---
@app.route("/login_signup")
def index_page():
    if "username" in session:
        return redirect(url_for("dashboard"))
    return render_template("signup_login.html")

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect(url_for("index_page"))
    return render_template(
        "dashboard.html",
        username=session["username"],
        email=session["email"]
    )
@app.route("/api")
def apis():
    return render_template("api_creation.html",username=session["username"],
        email=session["email"])

@app.route("/Graph")
def Graph():
    return render_template("Graph.html")

@app.route("/clone", methods=["GET"])
def clone_page():
    return render_template("Cloning.html")

@app.route("/Extracta_Page", methods=["GET"])
def Extract_page():
    return render_template("Extracta.html",username=session["username"],
        email=session["email"])

@app.route("/history")
def history_page():
    return render_template("history.html",username=session["username"],
        email=session["email"])

# --- User Auth ---
@app.route("/signup", methods=["POST"])
def signup():
    data = request.json or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password")

    if not username or not email or not password:
        return jsonify({"ok": False, "error": "All fields are required"}), 400

    if users_coll.find_one({"$or": [{"username": username}, {"email": email}]}):
        return jsonify({"ok": False, "error": "Username or email already exists"}), 409

    hashed_pw = generate_password_hash(password)
    users_coll.insert_one({
        "username": username,
        "email": email,
        "password": hashed_pw,
        "created_at": datetime.datetime.utcnow()
    })

    return jsonify({"ok": True, "message": "Signup successful"}), 201

@app.route("/login", methods=["POST"])
def login():
    data = request.json or {}
    identifier = (data.get("identifier") or "").strip()
    password = data.get("password")

    if not identifier or not password:
        return jsonify({"ok": False, "error": "All fields are required"}), 400

    user = users_coll.find_one({"$or": [{"username": identifier}, {"email": identifier}]})
    if not user or not check_password_hash(user["password"], password):
        return jsonify({"ok": False, "error": "Invalid credentials"}), 401

    session["username"] = user["username"]
    session["email"] = user["email"]

    return jsonify({"ok": True, "username": user["username"], "email": user["email"]}), 200

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index_page"))

@app.route("/")
def land():
    return render_template("index.html")

# --- API Management ---
@app.route("/create_api", methods=["POST"])
def create_api():
    username = (request.form.get("username") or "").strip()
    api_name = (request.form.get("api_name") or "").strip()
    description = (request.form.get("description") or "").strip()
    json_text = request.form.get("json_text", None)
    uploaded = request.files.get("file", None)

    if not username or not api_name:
        return jsonify({"ok": False, "error": "username & api_name required"}), 400

    safe_name = slugify(api_name)
    if apis_coll.find_one({"name": safe_name, "username": username}):
        return jsonify({"ok": False, "error": f"API '{safe_name}' already exists for user {username}."}), 409

    created_at = datetime.datetime.utcnow()

    # Case A: raw JSON
    if json_text and json_text.strip():
        try:
            parsed = json.loads(json_text)
            docs = [parsed] if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else None
            if docs is None: return jsonify({"ok": False, "error": "JSON must be object or array"}), 400
            meta = {"username": username, "name": safe_name, "display_name": api_name, "kind": "json",
                    "desc": description, "created_at": created_at}
            apis_coll.insert_one(meta)
            coll = db[f"api_{safe_name}"]
            coll.insert_many(docs if docs else [{"_empty": True}])
            api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
            return jsonify({"ok": True, "api_url": api_url, "meta": serialize_doc(meta)}), 201
        except Exception as e:
            return jsonify({"ok": False, "error": f"Invalid JSON: {e}"}), 400

    # Case B: file upload
    if uploaded and uploaded.filename:
        filename = secure_filename(uploaded.filename)
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
        if ext not in ALLOWED_EXT:
            return jsonify({"ok": False, "error": f"Unsupported file type: {ext}"}), 400
        file_bytes = uploaded.read()

        try:
            if ext in ("csv", "xls", "xlsx"):
                uploaded.stream.seek(0)
                if ext == "csv":
                    df = pd.read_csv(io.BytesIO(file_bytes))
                else:
                    df = pd.read_excel(io.BytesIO(file_bytes), sheet_name=0)
                records = df.fillna("").to_dict(orient="records")
                kind = "table"

            elif ext == "json":
                parsed = json.loads(file_bytes.decode("utf-8"))
                records = [parsed] if isinstance(parsed, dict) else parsed if isinstance(parsed, list) else None
                if records is None: return jsonify({"ok": False, "error": "JSON file must contain object or array"}), 400
                kind = "json-file"

            elif ext == "pdf":
                file_id = fs.put(file_bytes, filename=filename, contentType="application/pdf")
                meta = {"username": username, "name": safe_name, "display_name": api_name,
                        "kind": "pdf", "desc": description, "filename": filename,
                        "file_id": str(file_id), "created_at": created_at}
                apis_coll.insert_one(meta)
                api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
                file_url = request.host_url.rstrip("/") + f"/files/{str(file_id)}"
                return jsonify({"ok": True, "api_url": api_url, "file_url": file_url, "meta": serialize_doc(meta)}), 201

            else:
                return jsonify({"ok": False, "error": "Unsupported file type"}), 400

            # store table or json-file
            meta = {"username": username, "name": safe_name, "display_name": api_name,
                    "kind": kind, "desc": description, "filename": filename,
                    "created_at": created_at}
            apis_coll.insert_one(meta)
            coll = db[f"api_{safe_name}"]
            coll.insert_many(records if records else [{"_empty": True}])
            api_url = request.host_url.rstrip("/") + f"/api/{safe_name}"
            return jsonify({"ok": True, "api_url": api_url, "meta": serialize_doc(meta)}), 201

        except Exception as e:
            return jsonify({"ok": False, "error": f"Failed to process file: {e}"}), 500

    return jsonify({"ok": False, "error": "No data provided. Upload a file or paste JSON."}), 400

@app.route("/list_apis", methods=["GET"])
def list_apis():
    username = request.args.get("username", "").strip()
    if not username: return jsonify({"ok": False, "error": "username required"}), 400
    apis = [serialize_doc(doc) for doc in apis_coll.find({"username": username})]
    return jsonify({"ok": True, "apis": apis}), 200

@app.route("/delete_api", methods=["POST"])
def delete_api():
    data = request.json or {}
    username = (data.get("username") or "").strip()
    api_name = (data.get("api_name") or "").strip()
    if not username or not api_name: return jsonify({"ok": False, "error": "username & api_name required"}), 400

    safe_name = slugify(api_name)
    api = apis_coll.find_one({"username": username, "name": safe_name})
    if not api: return jsonify({"ok": False, "error": "API not found"}), 404

    try:
        if api.get("kind") == "pdf" and api.get("file_id"):
            fs.delete(ObjectId(api["file_id"]))
        coll_name = f"api_{safe_name}"
        if coll_name in db.list_collection_names():
            db.drop_collection(coll_name)
        apis_coll.delete_one({"username": username, "name": safe_name})
        return jsonify({"ok": True}), 200
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route("/api/<name>", methods=["GET"])
def serve_api(name):
    safe_name = slugify(name)
    api = apis_coll.find_one({"name": safe_name})
    if not api:
        return jsonify({"ok": False, "error": "API not found"}), 404

    kind = api.get("kind")
    if kind in ("json", "json-file", "table"):
        coll = db[f"api_{safe_name}"]
        docs = list(coll.find({}, {"_id": False}).limit(10000))
        return jsonify({"ok": True, "name": safe_name, "kind": kind, "data": docs})
    elif kind == "pdf":
        file_id = api.get("file_id")
        if not file_id:
            return jsonify({"ok": False, "error": "File not available"}), 404
        file_url = request.host_url.rstrip("/") + f"/files/{file_id}"
        return jsonify({"ok": True, "name": safe_name, "kind": "pdf", "file_url": file_url})
    else:
        return jsonify({"ok": False, "error": "Unsupported API kind"}), 400

@app.route("/files/<file_id>", methods=["GET"])
def serve_file(file_id):
    try:
        f = fs.get(ObjectId(file_id))
        return send_file(io.BytesIO(f.read()), download_name=f.filename, mimetype=f.content_type)
    except Exception:
        abort(404)

# --- History ---
@app.route("/get_history/<username>", methods=["GET"])
def get_history(username):
    docs = list(history_coll.find({"username": username}))
    for d in docs:
        d["_id"] = str(d["_id"])
        d["timestamp"] = d["timestamp"].isoformat()
    return jsonify(docs)

@app.route("/delete_history", methods=["POST"])
def delete_history():
    data = request.json
    _id = data.get("_id")
    if not _id:
        return jsonify({"error": "_id required"}), 400
    history_coll.delete_one({"_id": ObjectId(_id)})
    return jsonify({"ok": True})

@app.route("/delete_all_history/<username>", methods=["DELETE"])
def delete_all_history(username):
    history_coll.delete_many({"username": username})
    return jsonify({"ok": True})

@app.route("/extract", methods=["POST"])
def extract():
    try:
        payload = request.get_json(force=True)
        url = payload.get("url")
        mode = payload.get("mode") or "css"
        selector = payload.get("selector", "")
        sub_tag = payload.get("subTag")
        username = payload.get("username")
        print("hello"+username) # Hardcoded

        if not url:
            return jsonify({"error": "url required"}), 400

        html = render_page_html(url)
        result = extract_from_html(url, html, mode, selector, sub_tag)

        existing = history_coll.find_one({"username": username, "url": url})
        if existing:
            history_coll.update_one(
                {"_id": existing["_id"]},
                {"$set": {"mode": mode, "selector": selector, "sub_tag": sub_tag, "timestamp": datetime.datetime.utcnow()},
                 "$inc": {"counter": 1}}
            )
        else:
            history_coll.insert_one({
                "username": username,
                "url": url,
                "mode": mode,
                "selector": selector,
                "sub_tag": sub_tag,
                "timestamp": datetime.datetime.utcnow(),
                "counter": 1
            })

        return jsonify(result)
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/download/<fmt>", methods=["POST"])
def download(fmt):
    try:
        payload = request.get_json(force=True)
        url = payload.get("url")
        mode = payload.get("mode") or "css"
        selector = payload.get("selector", "")
        sub_tag = payload.get("subTag")
        if not url:
            return jsonify({"error": "url required"}), 400

        html = render_page_html(url)
        res = extract_from_html(url, html, mode, selector, sub_tag)

        rows = []
        max_len = max(len(res["text_items"]), len(res["images"]), len(res["videos"]), len(res["links"]))
        for i in range(max_len):
            rows.append({
                "text": res["text_items"][i] if i < len(res["text_items"]) else "",
                "image": res["images"][i] if i < len(res["images"]) else "",
                "video": res["videos"][i] if i < len(res["videos"]) else "",
                "link": res["links"][i] if i < len(res["links"]) else "",
            })

        df = pd.DataFrame(rows)
        buf = io.BytesIO()
        filename = f"extracted.{fmt}"

        if fmt == "csv":
            df.to_csv(buf, index=False)
            buf.seek(0)
            return send_file(buf, mimetype="text/csv", as_attachment=True, download_name=filename)
        elif fmt == "json":
            return jsonify(df.to_dict(orient="records"))
        elif fmt == "txt":
            txt = "\n".join(
                f"Text: {r['text']}\nImage: {r['image']}\nVideo: {r['video']}\nLink: {r['link']}\n---"
                for r in rows
            )
            buf.write(txt.encode("utf-8"))
            buf.seek(0)
            return send_file(buf, mimetype="text/plain", as_attachment=True, download_name=filename)
        elif fmt == "xlsx":
            with pd.ExcelWriter(buf, engine="xlsxwriter") as writer:
                df.to_excel(writer, index=False, sheet_name="Extracted")
            buf.seek(0)
            return send_file(buf, mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                             as_attachment=True, download_name=filename)
        else:
            return jsonify({"error": "unsupported format"}), 400
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500

@app.route("/clone", methods=["POST"])
def clone_endpoint():
    data = request.get_json() or {}
    url = (data.get("url") or "").strip()
    if not url:
        return jsonify({"error": "No URL provided"}), 400

    uid = uuid.uuid4().hex
    safe_name = sanitize_url_to_foldername(url)
    work_dir_name = f"{safe_name}_{uid}"
    work_dir = os.path.join(OUTPUT_ROOT, work_dir_name)

    try:
        project_path = run_cloner(url, work_dir)
    except Exception as e:
        try:
            shutil.rmtree(work_dir)
        except Exception:
            pass
        return jsonify({"error": f"Cloning failed: {str(e)}"}), 500

    zip_filename = f"{work_dir_name}.zip"
    zip_path = os.path.join(OUTPUT_ROOT, zip_filename)
    try:
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            for root, _, files in os.walk(project_path):
                for file in files:
                    abs_path = os.path.join(root, file)
                    rel_path = os.path.relpath(abs_path, project_path)
                    zf.write(abs_path, arcname=os.path.join(safe_name, rel_path))
    except Exception as e:
        return jsonify({"error": f"Failed to create zip: {str(e)}"}), 500

    return jsonify({"download_url": f"/download/{zip_filename}"}), 200

@app.route("/download/<path:filename>", methods=["GET"])
def download_file_route(filename):
    file_path = os.path.join(OUTPUT_ROOT, filename)
    if not os.path.isfile(file_path):
        abort(404)
    return send_from_directory(OUTPUT_ROOT, filename, as_attachment=True)


if __name__ == "__main__":
    print("Starting Extracta API Creator on http://0.0.0.0:5000")
    app.run(debug=True, host="0.0.0.0", port=5000)
