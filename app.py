# 1. IMPORTS AND REQUIRED LIBRARIES
import base64
import calendar
import hashlib
import hmac
import json
import math
import os
import re
import secrets
import secrets as py_secrets
import types
from datetime import date, datetime, timedelta
from urllib.parse import urlencode

import cloudinary
import cloudinary.uploader
import mysql.connector
import numpy as np
import pandas as pd
import requests
from cryptography.fernet import Fernet
from flask import (
    Flask,
    abort,
    flash as _flask_flash,
    jsonify,
    redirect,
    render_template as _flask_render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from itsdangerous import BadSignature, URLSafeSerializer
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.pipeline import Pipeline
from werkzeug.routing import BuildError
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

META_GRAPH_API_VERSION = (os.environ.get("META_GRAPH_API_VERSION", "v27.0").strip() or "v27.0")


cloudinary.config(
    cloud_name=os.environ.get("CLOUDINARY_CLOUD_NAME"),
    api_key=os.environ.get("CLOUDINARY_API_KEY"),
    api_secret=os.environ.get("CLOUDINARY_API_SECRET"),
    secure=True
)


# 3. FLASK APP, SESSION AND TEMPLATE CONFIGURATION

app = Flask(__name__)



app.secret_key = (os.environ.get("FLASK_SECRET_KEY") or "").strip()
if not app.secret_key:
    raise RuntimeError(
        "FLASK_SECRET_KEY is missing. Set one stable secret in Render Environment "
        "and use the same value for every deployment/worker."
    )


app.config.update(
    SESSION_PERMANENT=True,
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
    SESSION_REFRESH_EACH_REQUEST=True,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=os.environ.get("RENDER", "").strip().lower() == "true",
)










_TEMPLATE_VIEW_MAP = {
    "dashboard.html": "dashboard",
    "customer.html": "customer",
    "invoice.html": "invoice",
    "invoice_view.html": "invoice_view",
    "view_quotation.html": "quotation_view",
    "items.html": "items",
    "transactions.html": "transactions",
    "ai_leads.html": "ai_leads",
    "business_analytics.html": "business_analytics",
    "settings.html": "settings",
    "security.html": "security",
    "help_support.html": "help_support",
    "company_setup.html": "company_setup",
    "login.html": "login",
    "register.html": "register",
    "forecasting.html": "forecasting",
    "employees_team.html": "employees_team",
    "documents_reports.html": "documents_reports",
    "billing_payments.html": "billing_payments",
    "billing_history.html": "billing_history",
    "integrations.html": "integrations",
    "subscription_plans.html": "coming_soon",
    "usage_limits.html": "coming_soon",
    "notifications.html": "notifications",
}

def render_template(template_name, **context):
    """Render all app screens through the single index.html frontend."""
    name = str(template_name or "")
    if name == "index.html":
        context.setdefault("active_view", request.args.get("view", "dashboard"))
        return _flask_render_template("index.html", **context)

    
    
    if name in ("login.html", "register.html"):
        return _flask_render_template(name, **context)

    view = _TEMPLATE_VIEW_MAP.get(name)
    if view:
        context["active_view"] = view
        return _flask_render_template("index.html", **context)
    
    return _flask_render_template(name, **context)











ALTAIR_UI_CSS = r"""#altair-toast-container{position:fixed;top:22px;right:22px;z-index:2147483000;display:flex;flex-direction:column;gap:11px;width:min(390px,calc(100vw - 28px));pointer-events:none}
.altair-toast{pointer-events:auto;display:flex;align-items:flex-start;gap:12px;padding:15px 16px;border:1px solid rgba(255,255,255,.13);border-radius:16px;background:rgba(17,17,28,.96);color:#f7f8ff;box-shadow:0 18px 55px rgba(0,0,0,.28);backdrop-filter:blur(18px);font:500 14px/1.45 Inter,system-ui,sans-serif;animation:altairToastIn .28s ease both;overflow:hidden}
.altair-toast::before{content:"";width:4px;align-self:stretch;flex:0 0 4px;border-radius:5px;background:#00f0ff}.altair-toast.success::before{background:#22c55e}.altair-toast.error::before{background:#fb7185}.altair-toast.warning::before{background:#fbbf24}.altair-toast .altair-toast-icon{font-size:19px;line-height:1.2}.altair-toast .altair-toast-message{flex:1;overflow-wrap:anywhere}.altair-toast .altair-toast-close{border:0;background:transparent;color:#aab0c7;cursor:pointer;font-size:20px;line-height:1;padding:0 0 0 4px}.altair-toast.hide{animation:altairToastOut .22s ease forwards}
@keyframes altairToastIn{from{opacity:0;transform:translateX(18px)}to{opacity:1;transform:translateX(0)}}@keyframes altairToastOut{to{opacity:0;transform:translateX(18px)}}
#altair-loading-overlay{position:fixed;inset:0;z-index:2147482000;display:none;align-items:center;justify-content:center;padding:24px;background:rgba(6,8,20,.72);backdrop-filter:blur(9px)}#altair-loading-overlay.show{display:flex}
.altair-loading-card{width:min(440px,100%);padding:30px 28px;border:1px solid rgba(0,240,255,.28);border-radius:24px;background:linear-gradient(145deg,rgba(20,23,43,.98),rgba(13,14,27,.98));color:#f8faff;text-align:center;box-shadow:0 22px 80px rgba(0,0,0,.4),0 0 40px rgba(0,240,255,.08);font-family:Inter,system-ui,sans-serif}
.altair-loader-orbit{width:66px;height:66px;margin:0 auto 20px;border-radius:50%;border:3px solid rgba(0,240,255,.13);border-top-color:#00f0ff;border-right-color:#ff00d4;animation:altairSpin .9s linear infinite;position:relative}.altair-loader-orbit::after{content:"";position:absolute;inset:10px;border:2px dashed rgba(255,0,212,.65);border-radius:50%;animation:altairSpin 4s linear infinite reverse}@keyframes altairSpin{to{transform:rotate(360deg)}}
.altair-loading-title{font-size:20px;font-weight:800;margin:0 0 8px}.altair-loading-message{font-size:14px;color:#b8c1da;min-height:22px;margin:0}.altair-loading-track{height:5px;border-radius:99px;background:rgba(255,255,255,.09);overflow:hidden;margin:22px 0 0}.altair-loading-track span{display:block;height:100%;width:38%;border-radius:99px;background:linear-gradient(90deg,#00f0ff,#9d4edd,#ff00d4);animation:altairProgress 1.5s ease-in-out infinite alternate}@keyframes altairProgress{from{transform:translateX(-20%);width:25%}to{transform:translateX(280%);width:48%}}
button.altair-submitting{opacity:.72;cursor:wait!important}
@media(max-width:520px){#altair-toast-container{top:12px;right:12px;width:calc(100vw - 24px)}.altair-toast{padding:13px;border-radius:13px}.altair-loading-card{padding:26px 20px}}"""

ALTAIR_UI_JS = r"""(function(){
  if(window.__altairUIBooted)return;
  window.__altairUIBooted=true;
  const icons={success:'✓',error:'!',warning:'⚠',info:'i',message:'✓'};
  window.altairShowToast=function(message,category='success',duration=4200){
    const container=document.getElementById('altair-toast-container');if(!container||!message)return;
    category=String(category||'info').toLowerCase();if(!['success','error','warning','info','message'].includes(category))category='info';
    const toast=document.createElement('div');toast.className='altair-toast '+category;
    const icon=document.createElement('span');icon.className='altair-toast-icon';icon.textContent=icons[category]||'i';
    const text=document.createElement('div');text.className='altair-toast-message';text.textContent=String(message);
    const close=document.createElement('button');close.className='altair-toast-close';close.type='button';close.setAttribute('aria-label','Dismiss notification');close.textContent='×';
    const remove=()=>{if(!toast.isConnected)return;toast.classList.add('hide');setTimeout(()=>toast.remove(),240)};
    close.addEventListener('click',remove);toast.append(icon,text,close);container.appendChild(toast);setTimeout(remove,duration);
  };
  function readPayload(doc){try{const node=doc.querySelector('#altair-toast-payload');return node?JSON.parse(node.textContent||'[]'):[]}catch(e){return[]}}
  function displayPayload(items){(items||[]).forEach((item,i)=>setTimeout(()=>window.altairShowToast(item.message,item.category,4800),i*180))}
  displayPayload(readPayload(document));
  const overlay=document.getElementById('altair-loading-overlay');
  const loadingMessage=document.getElementById('altair-loading-message');let progressTimer=null;
  const progressMessages=['Searching Meta public Pages…','Checking available Page details and contact information…','Removing duplicate results…','Ranking the most relevant prospects…','Preparing your lead cards…'];
  function showLeadLoader(){if(!overlay)return;overlay.classList.add('show');document.body.style.overflow='hidden';if(loadingMessage)loadingMessage.textContent=progressMessages[0];let index=0;clearInterval(progressTimer);progressTimer=setInterval(()=>{index=(index+1)%progressMessages.length;if(loadingMessage)loadingMessage.textContent=progressMessages[index]},2600)}
  function hideLeadLoader(){if(overlay)overlay.classList.remove('show');document.body.style.overflow='';clearInterval(progressTimer);progressTimer=null}
  window.altairHideLeadLoader=hideLeadLoader;
  window.addEventListener('pageshow',hideLeadLoader);

  // Lead search uses normal navigation so the browser displays the returned results,
  // while the overlay remains visible until the new results page loads.
  document.addEventListener('submit',function(event){
    const form=event.target;if(!(form instanceof HTMLFormElement))return;
    if(form.dataset.altairNativeSubmit==='true'){
      if(form.dataset.altairLoading==='true'||/\/ai-leads\/search(?:$|\?)/.test(form.action))showLeadLoader();
      form.querySelectorAll('button[type="submit"],input[type="submit"]').forEach(b=>{b.classList.add('altair-submitting');b.disabled=true});
    }
  },true);

  // AJAX-style saves/updates/deletes: update the main content and keep the page shell.
  document.addEventListener('submit',async function(event){
    const form=event.target;if(!(form instanceof HTMLFormElement)||event.defaultPrevented)return;
    const method=(form.method||'GET').toUpperCase();
    if(method==='GET'||form.dataset.altairNativeSubmit==='true'||form.dataset.noAjax==='true'||form.hasAttribute('target'))return;
    if(form.dataset.altairBusy==='true'){event.preventDefault();return;}
    event.preventDefault();form.dataset.altairBusy='true';
    const submitter=event.submitter;const buttons=Array.from(form.querySelectorAll('button[type="submit"],input[type="submit"]'));
    buttons.forEach(b=>{b.dataset.altairWasDisabled=b.disabled?'1':'0';b.disabled=true;b.classList.add('altair-submitting')});
    try{
      const body=new FormData(form);if(submitter&&submitter.name&&!body.has(submitter.name))body.append(submitter.name,submitter.value||'');
      const response=await fetch(form.action||window.location.href,{method,body,credentials:'same-origin',headers:{'X-Requested-With':'XMLHttpRequest','Accept':'text/html, application/json'}});
      const contentType=(response.headers.get('content-type')||'').toLowerCase();
      if(contentType.includes('application/json')){
        const data=await response.json();window.altairShowToast(data.message||(response.ok?'Saved successfully.':'The action could not be completed.'),data.success?'success':(response.ok?'success':'error'));
        if(data.redirect_url){window.location.assign(data.redirect_url);return;}if(!response.ok)throw new Error(data.message||'Request failed');return;
      }
      const html=await response.text();const parsed=new DOMParser().parseFromString(html,'text/html');
      const messages=readPayload(parsed);const selector='main.main, .main, main, .main-content, #main-content, .page-content';
      const oldRoot=document.querySelector(selector);const newRoot=parsed.querySelector(selector);
      if(!response.ok){window.altairShowToast('The request could not be completed. Please check the form and try again.','error');return;}
      if(!oldRoot||!newRoot){window.location.assign(response.url||window.location.href);return;}
      document.title=parsed.title||document.title;oldRoot.replaceWith(document.importNode(newRoot,true));
      try{const u=new URL(response.url,window.location.href);if(u.origin===window.location.origin)history.replaceState({},'',u.pathname+u.search+u.hash)}catch(e){}
      displayPayload(messages);window.dispatchEvent(new CustomEvent('altair:page-updated',{detail:{url:response.url}}));
      // Re-run initializers that bind handlers to newly rendered page elements.
      document.dispatchEvent(new Event('DOMContentLoaded',{bubbles:true}));
    }catch(error){console.error('Altair AJAX form error:',error);window.altairShowToast('Could not save your changes. Please check your connection and try again.','error')}
    finally{delete form.dataset.altairBusy;buttons.forEach(b=>{b.disabled=b.dataset.altairWasDisabled==='1';b.classList.remove('altair-submitting');delete b.dataset.altairWasDisabled})}
  });
})();"""


def flash(message, category="message"):
    """Keep Flask flash behavior and also queue a toast notification."""
    _flask_flash(message, category)
    try:
        queue = session.get("_altair_ui_toasts", [])
        queue.append({"message": str(message), "category": str(category or "info")})
        session["_altair_ui_toasts"] = queue[-8:]
    except RuntimeError:
        pass


@app.after_request
def altair_ui_inject(response):
    """Embed toast/loading UI directly into HTML responses (no extra files)."""
    try:
        if (response.status_code == 200
                and "text/html" in (response.content_type or "")
                and not response.is_streamed
                and request.endpoint != "static"):
            html = response.get_data(as_text=True)
            toasts = session.pop("_altair_ui_toasts", [])
            session.modified = True
            payload = json.dumps(toasts, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
            injection = (
                '<style id="altair-ui-inline-styles">' + ALTAIR_UI_CSS + '</style>'
                '<div id="altair-toast-container" aria-live="polite" aria-atomic="false"></div>'
                '<div id="altair-loading-overlay" role="status" aria-live="polite" aria-label="Loading">'
                '<div class="altair-loading-card"><div class="altair-loader-orbit"></div>'
                '<h2 class="altair-loading-title" id="altair-loading-title">Finding potential customers</h2>'
                '<p class="altair-loading-message" id="altair-loading-message">Searching trusted sources. This may take a moment…</p>'
                '<div class="altair-loading-track"><span></span></div></div></div>'
                '<script type="application/json" id="altair-toast-payload">' + payload + '</script>'
                '<script id="altair-ui-inline-script">' + ALTAIR_UI_JS + '</script>'
            )
            match = re.search(r"</body\s*>", html, flags=re.IGNORECASE)
            if match:
                html = html[:match.start()] + injection + html[match.start():]
                response.set_data(html)
            else:
                response.set_data(html + injection)
    except Exception as ui_error:
        print("ALTAIR UI INJECTION ERROR:", ui_error)
    return response

UPLOAD_FOLDER = os.path.join(
    app.root_path,
    "static",
    "uploads"
)

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ALLOWED_EXTENSIONS = {
    "png",
    "jpg",
    "jpeg"
}


def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def format_money(value):
    """
    Format money using spaces for thousands.

    Examples:
        2000       -> 2 000
        20000      -> 20 000
        200000     -> 200 000
        2450.50    -> 2 450.50
        1000000    -> 1 000 000
    """

    if value is None:
        return "0"

    try:
        value = float(value)

        
        if value.is_integer():
            return f"{int(value):,}".replace(",", " ")

        
        return f"{value:,.2f}".replace(",", " ")

    except (ValueError, TypeError):
        return "0"



app.jinja_env.filters["money"] = format_money

# 6. DATABASE CONNECTION AND CURRENT USER / COMPANY HELPERS

def get_db_connection():
    """Open a MySQL connection using Render environment variables."""
    required = ("DB_HOST", "DB_USER", "DB_PASSWORD", "DB_NAME")
    missing = [key for key in required if not os.environ.get(key)]
    if missing:
        raise RuntimeError("Missing required database environment variables: " + ", ".join(missing))
    try:
        port = int(os.environ.get("DB_PORT", "3306"))
    except (TypeError, ValueError):
        port = 3306
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        port=port,
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ["DB_NAME"],
        ssl_verify_cert=False,
        connection_timeout=15,
        autocommit=False,
    )

def require_current_company():
    """
    Ensures that the authenticated user has a company.

    Returns:
        (user_id, company)
    """

    user_id = get_current_user_id()

    if not user_id:
        return None, None

    company = get_current_company()

    return user_id, company    


def get_current_user_id():
    """
    Returns the authenticated user's ID.

    IMPORTANT:
    Never take user_id from request.form, request.args,
    request.json, or the URL.
    Always use the Flask session.
    """

    return session.get("user_id")


def get_current_company():
    """
    Returns the company belonging to the currently
    authenticated user.

    The company is NEVER selected using a company_id
    supplied by the browser.
    """

    user_id = get_current_user_id()

    if not user_id:
        return None

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        return cursor.fetchone()

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()


def get_current_company_id():
    """
    Returns the database ID of the company belonging
    to the authenticated user.

    This value comes from the database after verifying
    ownership through the Flask session.
    """

    company = get_current_company()

    if not company:
        return None

    return company["id"]

# 7. COMPANY LOGO ROUTE

@app.route("/company-logo")
def company_logo():

    if "user_id" not in session:
        return "", 401

    user_id = session["user_id"]

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            SELECT logo
            FROM companies
            WHERE user_id = %s
            LIMIT 1
        """, (user_id,))

        company = cursor.fetchone()

        if not company or not company.get("logo"):
            return "", 404

        logo = company["logo"].strip()

        
        if logo.startswith("https://") or logo.startswith("http://"):
            return redirect(logo)

        
        if (
            "/" in logo
            or "\\" in logo
            or logo in (".", "..")
        ):
            return "", 404

        upload_folder = os.path.join(
            app.root_path,
            "static",
            "uploads"
        )

        logo_path = os.path.join(
            upload_folder,
            logo
        )

        if not os.path.isfile(logo_path):
            app.logger.warning(
                "Company logo file missing: %s",
                logo
            )
            return "", 404

        return send_from_directory(
            upload_folder,
            logo
        )

    except Exception:

        app.logger.exception(
            "COMPANY LOGO ROUTE ERROR"
        )

        return "", 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

@app.route(
    "/register",
    methods=["GET", "POST"]
)


# 8. USER REGISTRATION

def register():

    
    if request.method == "GET":

        return render_template(
            "register.html"
        )

    name = request.form.get(
        "name",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip().lower()

    password = request.form.get(
        "password",
        ""
    )

    
    

    if not name or not email or not password:

        flash(
            "Please fill in all fields.",
            "error"
        )

        return redirect(
            url_for("register")
        )

    if len(name) > 255:

        flash(
            "Your name is too long.",
            "error"
        )

        return redirect(
            url_for("register")
        )

    if len(email) > 254 or "@" not in email:

        flash(
            "Please enter a valid email address.",
            "error"
        )

        return redirect(
            url_for("register")
        )

    if len(password) < 8:

        flash(
            "Your password must contain at least 8 characters.",
            "error"
        )

        return redirect(
            url_for("register")
        )

    
    
    

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor(
            dictionary=True
        )

        
        
    
        cursor.execute(
            """
            SELECT id
            FROM users
            WHERE email = %s
            LIMIT 1
            """,
            (email,)
        )

        existing_user = cursor.fetchone()

        if existing_user:

            flash(
                "An account with this email already exists. "
                "Please log in instead.",
                "error"
            )

            return redirect(
                url_for("register")
            )
        

        password_hash = generate_password_hash(
            password
        )

        cursor.execute(
            """
            INSERT INTO users
            (
                name,
                email,
                password_hash
            )
            VALUES
            (
                %s,
                %s,
                %s
            )
            """,
            (
                name,
                email,
                password_hash
            )
        )

        db.commit()

        # Registration creates the account but does not sign the user in.
        # The user must authenticate through the login page before company setup.
        app.logger.info("New user account created. Login is required.")
        flash("Account created successfully. Please log in to continue.", "success")
        return redirect(url_for("login"))

    except Exception as e:

        if db:

            try:
                db.rollback()

            except Exception:
                pass

        app.logger.exception(
            "REGISTER ERROR: %s",
            e
        )

        flash(
            "Could not create your account. "
            "Please try again.",
            "error"
        )

        return redirect(
            url_for("register")
        )

    finally:

        if cursor:

            try:
                cursor.close()

            except Exception:
                pass

        if db:

            try:
                db.close()

            except Exception:
                pass

@app.route(
    "/login",
    methods=["GET", "POST"]
)


# 9. USER LOGIN

def login():

    
    if request.method == "GET" and session.get("user_id"):
        db_existing = None
        cur_existing = None
        try:
            db_existing = get_db_connection()
            cur_existing = db_existing.cursor(dictionary=True)
            cur_existing.execute("SELECT id FROM companies WHERE user_id=%s LIMIT 1", (session["user_id"],))
            return redirect(url_for("dashboard") if cur_existing.fetchone() else url_for("company_setup"))
        except Exception:
            session.clear()
        finally:
            if cur_existing:
                cur_existing.close()
            if db_existing:
                db_existing.close()

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        if not email or not password:

            flash(
                "Please enter your email and password.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        db = None
        cursor = None

        try:

            db = get_db_connection()

            cursor = db.cursor(
                dictionary=True
            )

            cursor.execute(
                """
                SELECT *
                FROM users
                WHERE email = %s
                LIMIT 1
                """,
                (email,)
            )

            user = cursor.fetchone()

            if user and user.get("password_hash") and check_password_hash(
                user["password_hash"],
                password
            ):
                
                session.clear()
                session.permanent = True
                session["show_workspace_loader"] = True
                session["user_id"] = user["id"]

                session["user_name"] = user["name"]

                session["user_email"] = user["email"]

                
                cursor.execute(
                    "SELECT id FROM companies WHERE user_id = %s LIMIT 1",
                    (user["id"],)
                )
                has_company = cursor.fetchone()
                flash("Welcome back!", "success")
                return redirect(url_for("dashboard") if has_company else url_for("company_setup"))

            flash(
                "Invalid email or password.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        except Exception as e:

            print(
                "LOGIN ERROR:",
                e
            )

            flash(
                "Unable to login right now.",
                "error"
            )

            return redirect(
                url_for("login")
            )

        finally:

            if cursor:
                cursor.close()

            if db:
                db.close()

    return render_template(
        "login.html"
    )

@app.route("/logout")


# 10. USER LOGOUT

def logout():

    session.clear()
    session.permanent = False

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("login")
    )

@app.route("/company-setup", methods=["GET", "POST"])


# 11. COMPANY PROFILE SETUP

def company_setup():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    if request.method == "GET":
        db_check = None
        cur_check = None
        try:
            db_check = get_db_connection()
            cur_check = db_check.cursor(dictionary=True)
            cur_check.execute("SELECT id FROM companies WHERE user_id = %s LIMIT 1", (user_id,))
            if cur_check.fetchone():
                return redirect(url_for("dashboard"))
        finally:
            if cur_check:
                cur_check.close()
            if db_check:
                db_check.close()
        return render_template("company_setup.html")

    print("========== COMPANY SETUP POST STARTED ==========")
    print("USER ID:", user_id)
    print("FORM FIELDS:", dict(request.form))
    print("UPLOADED FILES:", list(request.files.keys()))
    print("================================================")
    print("\n========== COMPANY SETUP DEBUG ==========")
    print("REQUEST METHOD:", request.method)
    print("USER ID:", session.get("user_id"))
    print("FORM DATA:", dict(request.form))
    print("FILES RECEIVED:", list(request.files.keys()))

    company_name = request.form.get("company_name", "").strip()
    industry = request.form.get("industry", "").strip()
    specialization = request.form.get("specialization", "").strip()
    description = request.form.get("description", "").strip()
    services = request.form.get("services", "").strip()

    print("\n========== COMPANY SETUP DEBUG ==========")
    print("USER ID:", session.get("user_id"))
    print("FORM DATA:", dict(request.form))
    print("FILES RECEIVED:", list(request.files.keys()))
    print("COMPANY NAME:", repr(company_name))
    print("INDUSTRY:", repr(industry))
    print("SPECIALIZATION:", repr(specialization))
    print("DESCRIPTION PROVIDED:", bool(description))
    print("SERVICES PROVIDED:", bool(services))
    print("========================================\n")
    
    
    

    company_name = request.form.get(
        "company_name",
        ""
    ).strip()

    industry = request.form.get(
        "industry",
        ""
    ).strip()

    specialization = request.form.get(
        "specialization",
        ""
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip()

    website = request.form.get(
        "website",
        ""
    ).strip()

    address = request.form.get(
        "address",
        ""
    ).strip()

    city = request.form.get(
        "city",
        ""
    ).strip()

    country = request.form.get(
        "country",
        ""
    ).strip()

    services = request.form.get(
        "services",
        ""
    ).strip()  
    
    

    if not company_name:
        print("COMPANY SETUP VALIDATION FAILED: company_name is empty")
        flash("Company name is required.", "error")
        return redirect(url_for("company_setup"))

    if not industry:
        print("COMPANY SETUP VALIDATION FAILED: industry is empty")
        flash("Please select your industry.", "error")
        return redirect(url_for("company_setup"))

    if not specialization:
        print("COMPANY SETUP VALIDATION FAILED: specialization is empty")
        flash("Please enter your company specialization.", "error")
        return redirect(url_for("company_setup"))

    if not description:

        print("COMPANY SETUP VALIDATION FAILED: description is empty")
        flash("Please enter your company description.", "error")
        return redirect(url_for("company_setup"))

    if not services:

        print("COMPANY SETUP VALIDATION FAILED: services is empty")
        flash("Please enter your company services or products.", "error")
        return redirect(url_for("company_setup"))

    
    
    

    logo = request.files.get("logo")

    logo_url = None

    if logo and logo.filename: 
        

        if not allowed_file(logo.filename):

            flash(
                "Invalid logo format. Please use PNG, JPG or JPEG.",
                "error"
            )

            return redirect(
                url_for("company_setup")
            )

        try:

            upload_result = cloudinary.uploader.upload(

                logo,

                folder="altair_business_suite/company_logos",

                public_id=f"company_{user_id}",

                overwrite=True,

                resource_type="image"
            )
            logo_url = upload_result.get("secure_url")

            
            
            logo_url = upload_result.get(
                "secure_url"
            )

            print(
                "CLOUDINARY LOGO URL:",
                logo_url
            )

        except Exception as e:

            print(
                "CLOUDINARY LOGO UPLOAD ERROR:",
                e
            )

            flash(
                "Could not upload company logo.",
                "error"
            )

            return redirect(
                url_for("company_setup")
            )


    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            SELECT id, logo
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        existing_company = cursor.fetchone()

        if existing_company:

            cursor.execute(
                """
                UPDATE companies
                SET
                    company_name = %s,
                    industry = %s,
                    specialization = %s,
                    description = %s,
                    phone = %s,
                    email = %s,
                    website = %s,
                    address = %s,
                    city = %s,
                    country = %s,
                    services = %s
                WHERE user_id = %s
                """,
                (
                    company_name,
                    industry,
                    specialization,
                    description,
                    phone,
                    email,
                    website,
                    address,
                    city,
                    country,
                    services,
                    user_id
                )
            )

            
            
            

            if logo_url:

                cursor.execute(
                    """
                    UPDATE companies
                    SET logo = %s
                    WHERE user_id = %s
                    """,
                    (
                        logo_url,
                        user_id
                    )
                )

        
        
        

        else:

            cursor.execute(
                """
                INSERT INTO companies
                (
                    user_id,
                    company_name,
                    industry,
                    specialization,
                    description,
                    phone,
                    email,
                    website,
                    address,
                    city,
                    country,
                    services,
                    logo
                )
                VALUES
                (
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s,
                    %s
                )
                """,
                (
                    user_id,
                    company_name,
                    industry,
                    specialization,
                    description,
                    phone,
                    email,
                    website,
                    address,
                    city,
                    country,
                    services,
                    logo_url
                )
            )

          

        db.commit()

        flash(
            "Company profile created successfully!",
            "success"
        )

        return redirect(
            url_for("dashboard")
        )

    except Exception as e:

        if db:

            db.rollback()

        print(
            "COMPANY SETUP ERROR:",
            e
        )

        flash(
            "Could not save company profile.",
            "error"
        )

        return redirect(
            url_for("company_setup")
        )

    
    
    

    finally:

        if cursor:

            cursor.close()

        if db:

            db.close()


# 12. REVENUE FORECASTING CALCULATION

def predict_next_month_revenue(monthly_revenue):

    """
    Machine-learning revenue prediction.

    monthly_revenue:
        List of dictionaries:
        [
            {"month": "2026-04", "revenue": 50000},
            {"month": "2026-05", "revenue": 57000},
            ...
        ]

    Returns:
        prediction
        confidence
        model
    """

    if not monthly_revenue:
        return {
            "prediction": 0,
            "confidence": 0,
            "model": "Insufficient data"
        }

    cleaned = []

    for row in monthly_revenue:

        try:

            value = float(
                row.get("revenue", 0) or 0
            )

            cleaned.append(value)

        except Exception:
            cleaned.append(0)

    
    while cleaned and cleaned[-1] == 0:
        cleaned.pop()

    
    if len(cleaned) < 3:

        if cleaned:

            prediction = sum(cleaned) / len(cleaned)

        else:

            prediction = 0

        return {
            "prediction": round(prediction, 2),
            "confidence": 25,
            "model": "Historical average"
        }

    

    X = np.array(
        range(1, len(cleaned) + 1)
    ).reshape(-1, 1)

    y = np.array(cleaned)

    model = LinearRegression()

    model.fit(X, y)

    next_period = np.array(
        [[len(cleaned) + 1]]
    )

    prediction = model.predict(
        next_period
    )[0]

    
    prediction = max(
        0,
        float(prediction)
    )

    
    

    try:

        r2 = model.score(X, y)

        confidence = int(
            max(
                20,
                min(
                    95,
                    r2 * 100
                )
            )
        )

    except Exception:

        confidence = 50

    return {
        "prediction": round(
            prediction,
            2
        ),
        "confidence": confidence,
        "model": "Linear Regression"
    }

OTIS_TRAINING_DATA = [
    
    ("hi", "greeting"), ("hello", "greeting"), ("hey Otis", "greeting"),
    ("good morning", "greeting"), ("good afternoon", "greeting"),
    ("good evening", "greeting"), ("hello there", "greeting"),
    ("hey there", "greeting"), ("how are you", "greeting"),
    ("good day Otis", "greeting"),

    
    ("thank you", "thanks"), ("thanks Otis", "thanks"),
    ("thank you for the help", "thanks"), ("that helped me", "thanks"),
    ("great thanks", "thanks"), ("I appreciate your help", "thanks"),
    ("thanks for explaining", "thanks"), ("much appreciated", "thanks"),

    
    ("what can you do", "help"), ("how can you help me", "help"),
    ("help me use this assistant", "help"), ("what can I ask you", "help"),
    ("show me examples of questions", "help"), ("what do you understand", "help"),
    ("how do I use Otis", "help"), ("what business questions can you answer", "help"),

    
    ("I have an error in the app", "troubleshooting"),
    ("help me fix this error", "troubleshooting"),
    ("the page is not working", "troubleshooting"),
    ("something is broken in the system", "troubleshooting"),
    ("I cannot save my invoice", "troubleshooting"),
    ("the application crashed", "troubleshooting"),
    ("why am I getting an error message", "troubleshooting"),
    ("help me troubleshoot a technical problem", "troubleshooting"),

    
    ("how much revenue did I make", "revenue"),
    ("what is my revenue", "revenue"), ("how much money did my business make", "revenue"),
    ("show me my sales revenue", "revenue"), ("what are my sales", "revenue"),
    ("how much have I earned", "revenue"), ("money made by my business", "revenue"),
    ("show my paid revenue", "revenue"), ("how much income have I collected", "revenue"),
    ("what revenue have I received", "revenue"), ("tell me about my earnings", "revenue"),
    ("how are my sales doing", "revenue"), ("total paid invoice amount", "revenue"),
    ("how much have customers paid me", "revenue"), ("income from paid invoices", "revenue"),

    
    ("what will my revenue be next month", "forecast"),
    ("predict my revenue", "forecast"), ("how much will I make next month", "forecast"),
    ("what is my revenue forecast", "forecast"), ("forecast my sales", "forecast"),
    ("what does the model predict", "forecast"), ("estimate future revenue", "forecast"),
    ("show my next month revenue prediction", "forecast"), ("predict future sales", "forecast"),
    ("how much revenue might I earn next month", "forecast"),
    ("give me a sales forecast", "forecast"), ("what is the expected revenue", "forecast"),

    
    ("how much are my expenses", "expenses"), ("show me my expenses", "expenses"),
    ("how much money am I spending", "expenses"), ("what are my business expenses", "expenses"),
    ("how much have I spent", "expenses"), ("show total spending", "expenses"),
    ("how much do my costs add up to", "expenses"), ("tell me about my spending", "expenses"),
    ("what are my recorded costs", "expenses"), ("how much have I paid out", "expenses"),
    ("show my expense total", "expenses"), ("are my expenses high", "expenses"),

    
    ("how many invoices do I have", "invoices"), ("show me my invoices", "invoices"),
    ("how many invoices are pending", "invoices"), ("how many invoices are overdue", "invoices"),
    ("what invoices have been paid", "invoices"), ("tell me my invoice status", "invoices"),
    ("show paid pending and overdue invoices", "invoices"),
    ("how many bills have I issued", "invoices"), ("which invoices are unpaid", "invoices"),
    ("give me an invoice summary", "invoices"), ("invoice collection status", "invoices"),

    
    ("how much money is outstanding", "cash_flow"),
    ("how much money am I waiting for", "cash_flow"),
    ("what is my cash flow situation", "cash_flow"),
    ("how much money is pending", "cash_flow"), ("how much money is overdue", "cash_flow"),
    ("how can I improve my cash flow", "cash_flow"),
    ("what payments are customers yet to make", "cash_flow"),
    ("how much have customers not paid", "cash_flow"),
    ("show my outstanding payments", "cash_flow"), ("am I waiting for payments", "cash_flow"),
    ("what is owed to my business", "cash_flow"), ("help me understand cashflow", "cash_flow"),

    
    ("how many customers do I have", "customers"), ("show me my customers", "customers"),
    ("how many clients are there", "customers"), ("tell me about my customers", "customers"),
    ("show my client base", "customers"), ("how many customer records exist", "customers"),
    ("give me a customer summary", "customers"), ("customer information overview", "customers"),
    ("how many clients have I registered", "customers"),

    
    ("show my loans", "loans"), ("what is my total outstanding loan balance", "loans"),
    ("how much principal is left on my loans", "loans"),
    ("how much interest is still outstanding", "loans"),
    ("how much loan repayment money have I received", "loans"),
    ("how much principal have I recovered", "loans"),
    ("how much interest have I earned from lending", "loans"),
    ("which loans are overdue", "loans"), ("how many loans are active", "loans"),
    ("give me a loan and lending summary", "loans"),
    ("what is pending and overdue in my loans", "loans"),
    ("how much money have I lent out", "loans"),

    
    ("how many leads do I have", "leads"), ("show me my leads", "leads"),
    ("how are my leads performing", "leads"), ("how many prospects are recorded", "leads"),
    ("show potential customers", "leads"), ("give me a lead summary", "leads"),
    ("how many new leads do I have", "leads"), ("how many leads converted", "leads"),
    ("what is my lead conversion rate", "leads"), ("show my prospect pipeline", "leads"),

    
    ("why are my leads not converting", "lead_conversion_analysis"),
    ("why do leads not become customers", "lead_conversion_analysis"),
    ("how can I convert more leads", "lead_conversion_analysis"),
    ("analyse my lead conversion", "lead_conversion_analysis"),
    ("analyze my sales funnel", "lead_conversion_analysis"),
    ("why are prospects not buying", "lead_conversion_analysis"),
    ("how do I improve lead conversion", "lead_conversion_analysis"),
    ("what is stopping leads from converting", "lead_conversion_analysis"),
    ("review my lead follow up", "lead_conversion_analysis"),

    
    ("what is my profit this month", "profitability"),
    ("how much profit did I make this month", "profitability"),
    ("show me my profit", "profitability"),
    ("am I making a profit", "profitability"),
    ("what is my net profit", "profitability"),
    ("compare my income and expenses", "profitability"),
    ("did my business make a profit", "profitability"),
    ("how much money did I keep after expenses", "profitability"),
    ("what are my profits this month", "profitability"),
    ("calculate my profit for this month", "profitability"),
    ("profit and loss summary", "profitability"),
    ("is my business profitable", "profitability"),

    
    ("how is my business doing", "business_health"),
    ("how is my business performing", "business_health"),
    ("how healthy is my business", "business_health"),
    ("what is my business health score", "business_health"),
    ("is my business performing well", "business_health"),
    ("give me a business overview", "business_health"),
    ("analyse my overall business performance", "business_health"),
    ("analyze the health of my company", "business_health"),
    ("how well is my business doing", "business_health"),
    ("review my business performance", "business_health"),

    
    ("what should I do to improve my business", "recommendations"),
    ("give me business advice", "recommendations"),
    ("what should I improve", "recommendations"),
    ("what do you recommend", "recommendations"),
    ("how can I grow my business", "recommendations"),
    ("which areas need attention", "recommendations"),
    ("how can I increase profits", "recommendations"),
    ("how can I reduce business costs", "recommendations"),
    ("what are my business priorities", "recommendations"),
    ("give me practical next steps", "recommendations"),
    ("how can I increase sales", "recommendations"),
    ("what are the biggest risks in my business", "recommendations"),
]

OTIS_QUESTIONS = [question for question, intent in OTIS_TRAINING_DATA]
OTIS_INTENTS = [intent for question, intent in OTIS_TRAINING_DATA]

otis_nlp_model = Pipeline([
    ("tfidf", TfidfVectorizer(
        lowercase=True,
        strip_accents="unicode",
        ngram_range=(1, 2),
        sublinear_tf=True,
        min_df=1,
    )),
    ("classifier", LogisticRegression(
        max_iter=2000,
        class_weight="balanced",
        C=4.0,
        random_state=42,
    )),
])

otis_nlp_model.fit(OTIS_QUESTIONS, OTIS_INTENTS)


altair_nlp_model = otis_nlp_model

print("OTIS SUPERVISED SKLEARN CHATBOT TRAINED")
print("Training examples:", len(OTIS_QUESTIONS))
print("Recognised intents:", len(set(OTIS_INTENTS)))




# 13. OTIS AI — LOAD BUSINESS DATA AND ANALYSE PERFORMANCE

def get_business_ai_data(user_id):

    db = None
    cursor = None

    try:

        
        
        

        db = get_db_connection()

        cursor = db.cursor(
            dictionary=True
        )

        
        
        

        company = get_current_company()


        if not company:

            raise PermissionError(
                "No company is associated with the authenticated user."
            )

        

        if int(company["user_id"]) != int(user_id):

            raise PermissionError(
                "Company ownership verification failed."
            )

        company_id = company["id"]

        
        
        

        verified_company = {

            "id": company_id,

            "company_name":
                company.get("company_name"),

            "industry":
                company.get("industry"),

            "specialization":
                company.get("specialization"),

            "description":
                company.get("description"),

            "services":
                company.get("services"),

            "city":
                company.get("city"),

            "country":
                company.get("country")
        }

        data = {}


        
        
        

        cursor.execute("""
            SELECT
                company_name,
                industry,
                specialization,
                description,
                services,
                city,
                country
            FROM companies
            WHERE user_id = %s
            LIMIT 1
        """, (user_id,))

        company = cursor.fetchone()

        data["company"] = company or {}

        
        
        

        cursor.execute("""
            SELECT
                DATE_FORMAT(
                    invoice_date,
                    '%Y-%m'
                ) AS month,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Paid'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS revenue

            FROM invoices

            WHERE user_id = %s

            GROUP BY
                DATE_FORMAT(
                    invoice_date,
                    '%Y-%m'
                )

            ORDER BY month ASC

            LIMIT 24
        """, (user_id,))

        monthly_revenue = cursor.fetchall()

        data["monthly_revenue"] = (
            monthly_revenue or []
        )

        
        
        

        cursor.execute("""
            SELECT

                COUNT(*) AS total,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Paid'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS paid_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Pending'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS pending_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Overdue'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS overdue_amount,

                SUM(
                    CASE
                        WHEN status = 'Paid'
                        THEN 1
                        ELSE 0
                    END
                ) AS paid_count,

                SUM(
                    CASE
                        WHEN status = 'Pending'
                        THEN 1
                        ELSE 0
                    END
                ) AS pending_count,

                SUM(
                    CASE
                        WHEN status = 'Overdue'
                        THEN 1
                        ELSE 0
                    END
                ) AS overdue_count

            FROM invoices

            WHERE user_id = %s
        """, (user_id,))

        data["invoices"] = (
            cursor.fetchone() or {}
        )

        
        

        

        cursor.execute("""
            SELECT
                COUNT(*) AS total
            FROM customers
            WHERE user_id = %s
        """, (user_id,))

        customer_data = cursor.fetchone()

        data["customers"] = (
            customer_data or {}
        )

        
        
        

        cursor.execute("""
            SELECT

                COUNT(*) AS total,

                SUM(
                    CASE
                        WHEN lead_status = 'New'
                        THEN 1
                        ELSE 0
                    END
                ) AS new_leads,

                SUM(
                    CASE
                        WHEN lead_status = 'Contacted'
                        THEN 1
                        ELSE 0
                    END
                ) AS contacted,

                SUM(
                    CASE
                        WHEN lead_status = 'Interested'
                        THEN 1
                        ELSE 0
                    END
                ) AS interested,

                SUM(
                    CASE
                        WHEN lead_status = 'Converted'
                        THEN 1
                        ELSE 0
                    END
                ) AS converted

            FROM leads

            WHERE user_id = %s
        """, (user_id,))

        data["leads"] = (
            cursor.fetchone() or {}
        )

        
        

        cursor.execute("""
            SELECT

                COUNT(*) AS count,

                COALESCE(
                    SUM(amount),
                    0
                ) AS total

            FROM expenses

            WHERE user_id = %s
        """, (user_id,))

        data["expenses"] = (
            cursor.fetchone() or {}
        )

        
        
        cursor.execute("""
            SELECT
                COALESCE(SUM(CASE WHEN status = 'Paid' THEN amount ELSE 0 END), 0) AS paid_revenue
            FROM invoices
            WHERE user_id = %s
              AND YEAR(invoice_date) = YEAR(CURRENT_DATE())
              AND MONTH(invoice_date) = MONTH(CURRENT_DATE())
        """, (user_id,))
        current_month_revenue = cursor.fetchone() or {}

        cursor.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM expenses
            WHERE user_id = %s
              AND YEAR(expense_date) = YEAR(CURRENT_DATE())
              AND MONTH(expense_date) = MONTH(CURRENT_DATE())
        """, (user_id,))
        current_month_expenses = cursor.fetchone() or {}

        month_revenue = float(current_month_revenue.get("paid_revenue", 0) or 0)
        month_expenses = float(current_month_expenses.get("total", 0) or 0)
        data["current_month_financials"] = {
            "paid_revenue": round(month_revenue, 2),
            "expenses": round(month_expenses, 2),
            "recorded_difference": round(month_revenue - month_expenses, 2),
        }

   
        

        cursor.execute("""
            SELECT

                COUNT(*) AS count,

                COALESCE(
                    SUM(amount),
                    0
                ) AS total

            FROM investments

            WHERE user_id = %s
        """, (user_id,))

        data["investments"] = (
            cursor.fetchone() or {}
        )


        

        cursor.execute("""
            SELECT
                COUNT(*) AS total_items
            FROM items
            WHERE user_id = %s
        """, (user_id,))

        data["inventory"] = (
            cursor.fetchone() or {}
        )

        
        

        cursor.execute("""
            SELECT

                COUNT(*) AS count,

                COALESCE(
                    SUM(
                        CASE
                            WHEN frequency = 'Monthly'
                            THEN amount

                            WHEN frequency = 'Weekly'
                            THEN amount * 4.33

                            WHEN frequency = 'Quarterly'
                            THEN amount / 3

                            WHEN frequency = 'Yearly'
                            THEN amount / 12

                            ELSE 0
                        END
                    ),
                    0
                ) AS monthly_cost

            FROM recurring_payments

            WHERE user_id = %s

            AND status = 'Active'
        """, (user_id,))

        data["recurring"] = (
            cursor.fetchone() or {}
        )

     
        
        data["loans"] = {
            "total_loans": 0, "active_count": 0, "paid_count": 0,
            "pending_count": 0, "overdue_count": 0,
            "principal_outstanding": 0, "interest_outstanding": 0,
            "total_outstanding": 0, "pending_amount": 0,
            "overdue_amount": 0, "repayments_received": 0,
            "principal_recovered": 0, "interest_collected": 0
        }
        try:
            cursor.execute("""
                SELECT COUNT(*) AS total_loans,
                       COALESCE(SUM(CASE WHEN loan_status IN ('Active','Approved') AND total_outstanding > 0 THEN 1 ELSE 0 END),0) AS active_count,
                       COALESCE(SUM(CASE WHEN loan_status='Completed' OR total_outstanding <= 0 THEN 1 ELSE 0 END),0) AS paid_count,
                       COALESCE(SUM(CASE WHEN total_outstanding > 0 AND (next_payment_date IS NULL OR next_payment_date >= CURRENT_DATE()) THEN 1 ELSE 0 END),0) AS pending_count,
                       COALESCE(SUM(CASE WHEN total_outstanding > 0 AND next_payment_date < CURRENT_DATE() THEN 1 ELSE 0 END),0) AS overdue_count,
                       COALESCE(SUM(principal_outstanding),0) AS principal_outstanding,
                       COALESCE(SUM(interest_outstanding),0) AS interest_outstanding,
                       COALESCE(SUM(total_outstanding),0) AS total_outstanding,
                       COALESCE(SUM(CASE WHEN total_outstanding > 0 AND (next_payment_date IS NULL OR next_payment_date >= CURRENT_DATE()) THEN total_outstanding ELSE 0 END),0) AS pending_amount,
                       COALESCE(SUM(CASE WHEN total_outstanding > 0 AND next_payment_date < CURRENT_DATE() THEN total_outstanding ELSE 0 END),0) AS overdue_amount
                FROM business_loans WHERE user_id=%s
            """, (user_id,))
            data["loans"].update(cursor.fetchone() or {})
            cursor.execute("""
                SELECT COALESCE(SUM(amount_received),0) AS repayments_received,
                       COALESCE(SUM(principal_paid),0) AS principal_recovered,
                       COALESCE(SUM(interest_paid),0) AS interest_collected
                FROM business_loan_repayments WHERE user_id=%s
            """, (user_id,))
            data["loans"].update(cursor.fetchone() or {})
        except Exception as loan_summary_error:
            app.logger.info("Otis loan summary is not available yet: %s", loan_summary_error)

        

        forecast = predict_next_month_revenue(
            monthly_revenue
        )

        data["forecast"] = forecast

        return data

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()













def altair_business_summary(
    business_data,
    analysis
):

    revenue = float(
        analysis.get(
            "paid_revenue",
            0
        ) or 0
    )

    forecast = float(
        analysis.get(
            "revenue_prediction",
            0
        ) or 0
    )

    confidence = float(
        analysis.get(
            "prediction_confidence",
            0
        ) or 0
    )

    overdue = float(
        analysis.get(
            "overdue_amount",
            0
        ) or 0
    )

    pending = float(
        analysis.get(
            "pending_amount",
            0
        ) or 0
    )

    expenses = float(
        analysis.get(
            "expenses",
            0
        ) or 0
    )

    conversion = float(
        analysis.get(
            "lead_conversion",
            0
        ) or 0
    )

    health = int(
        analysis.get(
            "health_score",
            0
        ) or 0
    )


    
    
    

    if health >= 80:

        health_text = (
            "The business currently shows "
            "strong overall indicators."
        )

    elif health >= 60:

        health_text = (
            "The business appears reasonably "
            "stable, but there are areas that "
            "should be monitored."
        )

    else:

        health_text = (
            "The business has several areas "
            "that require attention."
        )


    
    
    

    return (
        "ALTAIR BUSINESS ANALYSIS\n\n"

        f"REVENUE:\n"
        f"Recorded paid revenue is "
        f"{revenue:,.2f}.\n\n"

        f"FORECAST:\n"
        f"The current machine-learning forecast "
        f"is {forecast:,.2f} with approximately "
        f"{confidence:.1f}% confidence. "
        f"This is a prediction and not a guarantee.\n\n"

        f"CASH FLOW:\n"
        f"Pending invoices total "
        f"{pending:,.2f}, while overdue invoices "
        f"total {overdue:,.2f}.\n\n"

        f"EXPENSES:\n"
        f"Recorded expenses total "
        f"{expenses:,.2f}.\n\n"

        f"SALES:\n"
        f"Lead conversion is currently "
        f"{conversion:.1f}%.\n\n"

        f"BUSINESS HEALTH:\n"
        f"Current Altair health score is "
        f"{health}/100. "
        f"{health_text}"
    )


def altair_response_engine(intent, business_data, analysis):

    
    
    

    business_data = business_data or {}
    analysis = analysis or {}

    invoices = business_data.get("invoices") or {}
    customers = business_data.get("customers") or {}
    leads = business_data.get("leads") or {}
    expenses = business_data.get("expenses") or {}
    forecast = business_data.get("forecast") or {}
    recurring = business_data.get("recurring") or {}
    investments = business_data.get("investments") or {}
    inventory = business_data.get("inventory") or {}

    def number(data, key):
        try:
            return float(data.get(key, 0) or 0)
        except (TypeError, ValueError, AttributeError):
            return 0.0

    def count(data, key):
        return int(number(data, key))

    def money(value):
        return f"{value:,.2f}"

    
    
    

    if intent == "revenue":

        paid_revenue = number(invoices, "paid_amount")

        pending_amount = number(invoices, "pending_amount")

        overdue_amount = number(invoices, "overdue_amount")

        return (
            "Here is your recorded revenue overview:\n\n"
            f"Paid revenue: {money(paid_revenue)}\n"
            f"Pending invoices: {money(pending_amount)}\n"
            f"Overdue invoices: {money(overdue_amount)}\n\n"
            "Paid revenue represents money recorded against paid "
            "invoices. Pending and overdue invoices are amounts "
            "you may still need to collect."
        )

    
    
    

    if intent == "expenses":

        total_expenses = number(expenses, "total")

        monthly_recurring = number(recurring, "monthly_cost")

        if total_expenses == 0:

            return (
                "Your current business data shows no recorded "
                "expenses in the expense total.\n\n"
                "If you have already recorded expenses, check that "
                "they are being saved correctly and associated "
                "with your account."
            )

        return (
            "Here is your expense overview:\n\n"
            f"Recorded expenses: {money(total_expenses)}\n"
            f"Estimated monthly recurring costs: "
            f"{money(monthly_recurring)}\n\n"
            "To control spending, review your largest expenses, "
            "compare recurring payments with your revenue, and "
            "identify costs that can be reduced without harming "
            "business operations."
        )

    
    
    

    if intent == "cash_flow":

        paid_revenue = number(invoices, "paid_amount")

        pending_amount = number(invoices, "pending_amount")

        overdue_amount = number(invoices, "overdue_amount")

        total_expenses = number(expenses, "total")

        monthly_recurring = number(recurring, "monthly_cost")

        outstanding = pending_amount + overdue_amount

        estimated_difference = paid_revenue - total_expenses

        return (
            "Here is your recorded cash-flow overview:\n\n"
            f"Paid invoice revenue: {money(paid_revenue)}\n"
            f"Pending invoices: {money(pending_amount)}\n"
            f"Overdue invoices: {money(overdue_amount)}\n"
            f"Total outstanding invoices: {money(outstanding)}\n"
            f"Recorded expenses: {money(total_expenses)}\n"
            f"Monthly recurring costs: {money(monthly_recurring)}\n\n"
            f"Paid revenue minus recorded expenses: "
            f"{money(estimated_difference)}\n\n"
            "Recommended actions:\n"
            "1. Follow up on overdue invoices.\n"
            "2. Contact customers with pending payments.\n"
            "3. Review recurring payments and unnecessary costs.\n"
            "4. Plan upcoming payments around expected collections.\n\n"
            "Important: The difference above is a simple comparison "
            "of the recorded totals. It is not necessarily your "
            "actual cash balance or accounting profit."
        )

    
    
    

    if intent == "invoices":

        total = count(invoices, "total")

        paid_count = count(invoices, "paid_count")

        pending_count = count(invoices, "pending_count")

        overdue_count = count(invoices, "overdue_count")

        pending_amount = number(invoices, "pending_amount")

        overdue_amount = number(invoices, "overdue_amount")

        return (
            "Here is your invoice overview:\n\n"
            f"Total invoices: {total}\n"
            f"Paid invoices: {paid_count}\n"
            f"Pending invoices: {pending_count}\n"
            f"Overdue invoices: {overdue_count}\n\n"
            f"Pending amount: {money(pending_amount)}\n"
            f"Overdue amount: {money(overdue_amount)}\n\n"
            "Recommended action: Prioritise overdue invoices, "
            "then follow up on pending payments."
        )

    
    
    if intent == "loans":
        loans = data.get("loans") or {}
        return (
            "Here is your loan and lending overview from the records saved for this business:\n\n"
            f"Total loan records: {count(loans, 'total_loans')}\n"
            f"Active loans: {count(loans, 'active_count')}\n"
            f"Completed / paid loans: {count(loans, 'paid_count')}\n"
            f"Pending loans: {count(loans, 'pending_count')} — {money(number(loans, 'pending_amount'))}\n"
            f"Overdue loans: {count(loans, 'overdue_count')} — {money(number(loans, 'overdue_amount'))}\n\n"
            f"Principal still outstanding: {money(number(loans, 'principal_outstanding'))}\n"
            f"Interest still outstanding: {money(number(loans, 'interest_outstanding'))}\n"
            f"Total outstanding: {money(number(loans, 'total_outstanding'))}\n\n"
            f"Repayments received: {money(number(loans, 'repayments_received'))}\n"
            f"Principal recovered: {money(number(loans, 'principal_recovered'))}\n"
            f"Interest earned: {money(number(loans, 'interest_collected'))}\n\n"
            "Accounting note: principal recovered is a return of lent capital, not sales revenue. Interest collected is lending income."
        )

    
    

    if intent == "customers":

        total_customers = count(customers, "total")

        return (
            "Here is your customer overview:\n\n"
            f"Total recorded customers: {total_customers}\n\n"
            "To improve customer retention, follow up with existing "
            "customers, respond quickly to enquiries, and identify "
            "customers who may need your services again.\n\n"
            "This summary uses your recorded customer count. "
            "Customer spending and retention trends require those "
            "additional figures to be available in your business data."
        )

    
    
    

    if intent == "leads":

        total_leads = count(leads, "total")

        converted_leads = count(leads, "converted")

        if total_leads > 0:

            conversion_rate = (
                converted_leads / total_leads
            ) * 100

        else:

            conversion_rate = 0

        unconverted_leads = max(
            total_leads - converted_leads,
            0
        )

        return (
            "Here is your lead overview:\n\n"
            f"Total recorded leads: {total_leads}\n"
            f"Converted leads: {converted_leads}\n"
            f"Leads not recorded as converted: {unconverted_leads}\n"
            f"Recorded conversion rate: {conversion_rate:.1f}%\n\n"
            "Recommended actions:\n"
            "1. Follow up with promising leads.\n"
            "2. Contact leads who have not responded.\n"
            "3. Record lead outcomes accurately.\n"
            "4. Compare conversion rates over time.\n\n"
            "The conversion rate depends on the lead statuses "
            "recorded in your database."
        )

    
    
    

    if intent == "forecast":

        prediction = number(forecast, "prediction")

        confidence = number(forecast, "confidence")

        if not forecast or "prediction" not in forecast:

            return (
                "I could not find a revenue forecast in your "
                "current business data.\n\n"
                "Check that your forecasting model has generated "
                "a prediction and that the result is included "
                "in get_business_ai_data()."
            )

        return (
            "Here is your revenue forecast:\n\n"
            f"Predicted revenue for the next month: "
            f"{money(prediction)}\n"
            f"Model confidence reported by your application: "
            f"{confidence:.1f}%\n\n"
            "This is a model-generated estimate, not a guarantee "
            "of future revenue. Its usefulness depends on the "
            "quality and quantity of your historical data."
        )

    
    
    

    if intent == "business_health":

        health_score = number(analysis, "health_score")

        paid_revenue = number(invoices, "paid_amount")

        total_expenses = number(expenses, "total")

        pending_amount = number(invoices, "pending_amount")

        overdue_amount = number(invoices, "overdue_amount")

        total_leads = count(leads, "total")

        converted_leads = count(leads, "converted")

        outstanding = pending_amount + overdue_amount

        if total_leads > 0:

            conversion_rate = (
                converted_leads / total_leads
            ) * 100

        else:

            conversion_rate = 0

        if health_score <= 0:

            health_description = (
                "A health score is not currently available."
            )

        elif health_score >= 80:

            health_description = (
                "Your recorded indicators suggest a strong position."
            )

        elif health_score >= 60:

            health_description = (
                "Your recorded indicators suggest room for improvement."
            )

        else:

            health_description = (
                "Your recorded indicators suggest that several "
                "areas may need attention."
            )

        return (
            "Here is your business performance overview:\n\n"
            f"Business health score: {health_score:.0f}/100\n"
            f"Paid invoice revenue: {money(paid_revenue)}\n"
            f"Recorded expenses: {money(total_expenses)}\n"
            f"Outstanding invoices: {money(outstanding)}\n"
            f"Recorded leads: {total_leads}\n"
            f"Converted leads: {converted_leads}\n"
            f"Lead conversion rate: {conversion_rate:.1f}%\n\n"
            f"{health_description}\n\n"
            "These figures describe the data currently available "
            "to Altair. The health score is an internal indicator, "
            "not a formal financial assessment."
        )

    
    
    

    if intent == "recommendations":

        recommendations = []

        pending_amount = number(invoices, "pending_amount")

        overdue_amount = number(invoices, "overdue_amount")

        paid_revenue = number(invoices, "paid_amount")

        total_expenses = number(expenses, "total")

        monthly_recurring = number(recurring, "monthly_cost")

        total_leads = count(leads, "total")

        converted_leads = count(leads, "converted")

        

        if overdue_amount > 0:

            recommendations.append(
                f"COLLECT OVERDUE PAYMENTS: You have "
                f"{money(overdue_amount)} in overdue invoices. "
                "Contact the affected customers and agree on "
                "payment dates."
            )

        

        if pending_amount > 0:

            recommendations.append(
                f"FOLLOW UP ON PENDING INVOICES: "
                f"{money(pending_amount)} is pending. "
                "Send payment reminders and confirm expected "
                "payment dates."
            )

        

        if total_expenses > 0:

            recommendations.append(
                f"REVIEW EXPENSES: Your recorded expense total is "
                f"{money(total_expenses)}. Review expense categories "
                "and identify avoidable costs."
            )

        

        if monthly_recurring > 0:

            recommendations.append(
                f"CHECK RECURRING COSTS: Your estimated monthly "
                f"recurring payments are {money(monthly_recurring)}. "
                "Check whether each payment is still necessary."
            )

        

        if total_leads > converted_leads:

            recommendations.append(
                f"IMPROVE LEAD FOLLOW-UP: {total_leads - converted_leads} "
                "leads are not recorded as converted. Review them "
                "and follow up with promising prospects."
            )

        

        if total_expenses > paid_revenue:

            recommendations.append(
                "REVIEW REVENUE AND SPENDING: Recorded expenses "
                "exceed recorded paid invoice revenue. Review your "
                "financial records and upcoming payment obligations."
            )

        

        if not recommendations:

            recommendations.append(
                "Keep your customer, invoice, lead, and expense "
                "records up to date. Review performance regularly "
                "so that changes are detected early."
            )

        return (
            "Here are Otis's recommendations based on your "
            "currently recorded business data:\n\n"
            + "\n\n".join(
                f"{index}. {item}"
                for index, item in enumerate(
                    recommendations,
                    start=1
                )
            )
        )

    
    
    

    return (
        "I can analyse your recorded business information, "
        "but I could not confidently identify what you want to know.\n\n"
        "Try asking:\n"
        "• How is my business performing?\n"
        "• How much revenue have I collected?\n"
        "• How can I improve my cash flow?\n"
        "• Which invoices are overdue?\n"
        "• How can I reduce expenses?\n"
        "• How many leads have converted?\n"
        "• What should I improve in my business?\n"
        "• What is my revenue forecast?"
    )













altair_response_engine_legacy = altair_response_engine


def _altair_normalise_text(value):
    value = str(value or "").lower().strip()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    return re.sub(r"\s+", " ", value).strip()


def understand_altair_question(question):
    """
    Predict the user's intent with the supervised scikit-learn classifier.
    Low-confidence predictions are rejected rather than treated as facts.
    """
    if not isinstance(question, str) or not question.strip():
        return {"intent": "unknown", "confidence": 0.0}

    cleaned = _altair_normalise_text(question)
    if not cleaned:
        return {"intent": "unknown", "confidence": 0.0}

    try:
        probabilities = otis_nlp_model.predict_proba([cleaned])[0]
        classes = otis_nlp_model.classes_
        best_index = int(probabilities.argmax())
        intent = str(classes[best_index])
        confidence = float(probabilities[best_index] * 100)

        
        
        if confidence < 32.0:
            return {"intent": "unknown", "confidence": round(confidence, 2)}

        return {"intent": intent, "confidence": round(confidence, 2)}
    except Exception as exc:
        app.logger.exception("OTIS INTENT CLASSIFICATION ERROR: %s", exc)
        return {"intent": "unknown", "confidence": 0.0}


def generate_business_advice(business_data):
    """Calculate an explainable 0-100 indicator from the available records."""
    data = business_data or {}
    invoices = data.get("invoices") or {}
    leads = data.get("leads") or {}
    expenses = data.get("expenses") or {}
    recurring = data.get("recurring") or {}
    forecast = data.get("forecast") or {}

    def num(source, key):
        try:
            return max(0.0, float((source or {}).get(key, 0) or 0))
        except (TypeError, ValueError, AttributeError):
            return 0.0

    paid = num(invoices, "paid_amount")
    pending = num(invoices, "pending_amount")
    overdue = num(invoices, "overdue_amount")
    invoice_count = int(num(invoices, "total"))
    expense_total = num(expenses, "total")
    monthly_cost = num(recurring, "monthly_cost")
    total_leads = int(num(leads, "total"))
    converted = int(num(leads, "converted"))
    converted = min(converted, total_leads) if total_leads else 0
    conversion = (converted / total_leads * 100) if total_leads else 0.0

    
    
    if invoice_count > 0:
        total_invoice_value = paid + pending + overdue
        overdue_share = overdue / total_invoice_value if total_invoice_value else 0
        pending_share = pending / total_invoice_value if total_invoice_value else 0
        collection_score = max(0.0, 30.0 - min(30.0, overdue_share * 60 + pending_share * 15))
    else:
        collection_score = 18.0

    
    if paid > 0:
        expense_ratio = expense_total / paid
        if expense_ratio <= 0.50: expense_score = 25.0
        elif expense_ratio <= 0.75: expense_score = 21.0
        elif expense_ratio <= 1.00: expense_score = 16.0
        elif expense_ratio <= 1.50: expense_score = 9.0
        else: expense_score = 3.0
    else:
        expense_score = 15.0 if expense_total == 0 else 5.0

    
    
    if total_leads > 0:
        if conversion >= 25: lead_score = 25.0
        elif conversion >= 15: lead_score = 20.0
        elif conversion >= 5: lead_score = 14.0
        else: lead_score = 7.0
    else:
        lead_score = 15.0

    
    monthly_rows = data.get("monthly_revenue") or []
    monthly_values = []
    for row in monthly_rows[-3:]:
        try:
            monthly_values.append(max(0.0, float((row or {}).get("revenue", 0) or 0)))
        except (TypeError, ValueError, AttributeError):
            continue
    if monthly_values:
        avg_monthly_revenue = sum(monthly_values) / len(monthly_values)
        if monthly_cost <= 0:
            recurring_score = 20.0
        elif avg_monthly_revenue <= 0:
            recurring_score = 3.0
        else:
            recurring_ratio = monthly_cost / avg_monthly_revenue
            if recurring_ratio <= 0.30: recurring_score = 20.0
            elif recurring_ratio <= 0.50: recurring_score = 15.0
            elif recurring_ratio <= 0.80: recurring_score = 10.0
            elif recurring_ratio <= 1.00: recurring_score = 5.0
            else: recurring_score = 2.0
    else:
        avg_monthly_revenue = 0.0
        recurring_score = 15.0 if monthly_cost <= 0 else 10.0

    components = {
        "payment_collection": round(collection_score),
        "expense_control": round(expense_score),
        "lead_conversion": round(lead_score),
        "recurring_costs": round(recurring_score),
    }
    health_score = int(round(sum(components.values())))

    issues = []
    if overdue > 0:
        issues.append({"priority": "high", "area": "Cash collection", "finding": f"{overdue:,.2f} is recorded as overdue.", "action": "Contact overdue customers, confirm disputes, and agree on payment dates."})
    if pending > 0:
        issues.append({"priority": "medium", "area": "Pending payments", "finding": f"{pending:,.2f} is still recorded as pending.", "action": "Send reminders before due dates and track each promised payment."})
    if paid > 0 and expense_total > paid:
        issues.append({"priority": "high", "area": "Expense pressure", "finding": "Recorded expenses exceed recorded paid invoice revenue.", "action": "Review expenses and upcoming obligations; this comparison is not a full profit calculation."})
    if total_leads > 0 and conversion < 10:
        issues.append({"priority": "high", "area": "Lead conversion", "finding": f"Recorded lead conversion is {conversion:.1f}%.", "action": "Follow up quickly, qualify prospects, record outcomes, and review lost-lead reasons."})
    if total_leads > converted and total_leads > 0 and int(num(leads, "new_leads")) > 0:
        issues.append({"priority": "medium", "area": "Lead follow-up", "finding": f"{int(num(leads, 'new_leads'))} leads are still marked New.", "action": "Prioritise contacting new leads and update their status after every interaction."})
    if monthly_cost > 0 and monthly_values and avg_monthly_revenue > 0 and monthly_cost > avg_monthly_revenue * 0.5:
        issues.append({"priority": "high", "area": "Recurring costs", "finding": "Active recurring costs are more than half of the recent average monthly paid revenue.", "action": "Review subscriptions, rent, and other recurring commitments before adding new fixed costs."})
    if not issues:
        issues.append({"priority": "info", "area": "Record quality", "finding": "No major issue was detected from the available summary figures.", "action": "Keep invoices, expenses, leads, and customer outcomes updated so trends remain reliable."})

    return {
        "health_score": health_score,
        "health_components": components,
        "priority_issues": issues,
        "paid_revenue": round(paid, 2),
        "overdue_amount": round(overdue, 2),
        "pending_amount": round(pending, 2),
        "expenses": round(expense_total, 2),
        "monthly_recurring": round(monthly_cost, 2),
        "lead_conversion": round(conversion, 1),
        "revenue_prediction": forecast.get("prediction", 0),
        "prediction_confidence": forecast.get("confidence", 0),
    }


def altair_response_engine(intent, business_data, analysis):
    data = business_data or {}
    analysis = analysis or {}
    invoices = data.get("invoices") or {}
    leads = data.get("leads") or {}

    def val(source, key):
        try:
            return float((source or {}).get(key, 0) or 0)
        except (TypeError, ValueError, AttributeError):
            return 0.0

    def count(source, key):
        return int(val(source, key))

    def money(amount):
        return f"{amount:,.2f}"

    if intent == "help":
        return (
            "I'm Otis, your business advisor. I can analyse the records saved in your account, "
            "explain trends, highlight risks, and suggest practical next steps.\n\n"
            "Try asking:\n"
            "• How is my business performing?\n"
            "• What are my biggest business problems?\n"
            "• Why are my leads not converting?\n"
            "• How much revenue is paid, pending, or overdue?\n"
            "• Are my expenses too high?\n"
            "• What is my revenue forecast?\n"
            "• How can I improve cash flow?\n\n"
            "I only know what is recorded in your Altair account; I won't pretend to know an unrecorded reason or event."
        )

    if intent == "troubleshooting":
        return (
            "I can help you work through the issue, but I can't see your screen or server logs from this message alone.\n\n"
            "Please send me:\n"
            "1. The exact error message (copy it from the page or terminal).\n"
            "2. Which page or action caused it (for example, Login, Invoice, Inventory, or AI Lead Finder).\n"
            "3. What you clicked or changed immediately before it happened.\n\n"
            "Remove passwords, API keys, database credentials, and other secrets before sharing logs. I'll use the actual error text to narrow down the cause instead of guessing."
        )

    if intent == "lead_conversion_analysis":
        total = count(leads, "total")
        converted = min(count(leads, "converted"), total)
        new_count = count(leads, "new_leads")
        contacted = count(leads, "contacted")
        interested = count(leads, "interested")
        rate = converted / total * 100 if total else 0.0
        if total == 0:
            return (
                "I can't yet determine why leads are not converting because there are no leads recorded in the data I received.\n\n"
                "Add/import leads and update each lead's status as you contact them. Once there are records, I can compare New, Contacted, Interested, and Converted counts."
            )
        result = (
            "LEAD CONVERSION ANALYSIS\n\n"
            f"Total recorded leads: {total}\n"
            f"New: {new_count}\n"
            f"Contacted: {contacted}\n"
            f"Interested: {interested}\n"
            f"Converted: {converted}\n"
            f"Recorded conversion rate: {rate:.1f}%\n\n"
        )
        observations = []
        if new_count:
            observations.append(f"{new_count} lead(s) are still marked New, which points to a follow-up queue to work through.")
        if contacted + interested > converted:
            observations.append("There are leads recorded as Contacted/Interested that have not been marked Converted. The status totals alone do not reveal why they did not buy.")
        if rate < 10:
            observations.append("The recorded conversion rate is low enough to justify reviewing lead quality, response time, offer fit, pricing, trust signals, and follow-up consistency.")
        if not observations:
            observations.append("The saved status counts do not show an obvious follow-up bottleneck. Review recent lost deals and compare conversion by lead source to find more specific patterns.")
        result += "What the records suggest:\n" + "\n".join(f"• {item}" for item in observations)
        result += (
            "\n\nRecommended next steps:\n"
            "1. Contact New leads promptly and log the outcome.\n"
            "2. Give interested prospects a clear next step, quote, or meeting.\n"
            "3. Record a reason when a lead is lost (price, timing, no response, poor fit, or competitor).\n"
            "4. Compare conversion by source and service after enough outcomes have been recorded.\n\n"
            "Important: these are diagnostic possibilities, not confirmed causes. Altair cannot infer a buyer's reason unless it is recorded."
        )
        return result

    if intent == "business_health":
        score = int(val(analysis, "health_score"))
        components = analysis.get("health_components") or {}
        issues = analysis.get("priority_issues") or []
        description = (
            "strong recorded indicators" if score >= 80 else
            "a mixed picture with areas to monitor" if score >= 60 else
            "several areas that may need attention"
        )
        component_lines = [
            f"• Payment collection: {components.get('payment_collection', 'N/A')}/30",
            f"• Expense control: {components.get('expense_control', 'N/A')}/25",
            f"• Lead conversion: {components.get('lead_conversion', 'N/A')}/25",
            f"• Recurring costs: {components.get('recurring_costs', 'N/A')}/20",
        ]
        issue_lines = [f"• {item.get('area', 'Business')}: {item.get('finding', '')} Next step: {item.get('action', '')}" for item in issues[:4]]
        return (
            "BUSINESS HEALTH CHECK\n\n"
            f"Otis business-health indicator: {score}/100\n"
            f"Overall reading: Your recorded figures show {description}.\n\n"
            "Score breakdown (each component is weighted):\n" + "\n".join(component_lines) +
            "\n\nRecorded figures:\n"
            f"• Paid invoice revenue: {money(val(invoices, 'paid_amount'))}\n"
            f"• Pending invoices: {money(val(invoices, 'pending_amount'))}\n"
            f"• Overdue invoices: {money(val(invoices, 'overdue_amount'))}\n"
            f"• Recorded expenses: {money(val(data.get('expenses'), 'total'))}\n"
            f"• Leads converted: {count(leads, 'converted')} of {count(leads, 'total')}\n\n"
            "Main areas to review:\n" + "\n".join(issue_lines) +
            "\n\nThis is an internal operational indicator based on the records available to Altair, not a formal accounting, credit, or investment assessment. Missing or incomplete records can change the score."
        )

    if intent == "profitability":
        monthly = data.get("current_month_financials") or {}
        month_revenue = val(monthly, "paid_revenue")
        month_expenses = val(monthly, "expenses")
        difference = val(monthly, "recorded_difference")
        label = "positive recorded difference" if difference > 0 else (
            "negative recorded difference" if difference < 0 else "break-even recorded difference"
        )
        return (
            "CURRENT-MONTH PROFITABILITY SNAPSHOT\\n\\n"
            f"Paid invoice revenue recorded this month: {money(month_revenue)}\\n"
            f"Expenses recorded this month: {money(month_expenses)}\\n"
            f"Revenue minus recorded expenses: {money(difference)}\\n\\n"
            f"The current records show a {label}. This is a simple operational estimate, "
            "not a formal accounting profit figure: it excludes any income, costs, taxes, "
            "or adjustments that have not been entered in Altair."
        )

    if intent == "recommendations":
        issues = analysis.get("priority_issues") or []
        lines = []
        for item in issues[:5]:
            lines.append(f"{len(lines)+1}. {item.get('area', 'Priority')} — {item.get('finding', '')} Action: {item.get('action', '')}")
        if not lines:
            lines = ["Keep your invoices, expenses, lead statuses, and customer records up to date; revisit these indicators regularly."]
        return "OTIS BUSINESS PRIORITIES\n\n" + "\n\n".join(lines) + "\n\nThese priorities are based on the data currently recorded in your account."

    
    return altair_response_engine_legacy(intent, business_data, analysis)

OTIS_APP_KNOWLEDGE = {
    "dashboard": ("Dashboard", "/", "Shows a business overview, performance indicators, forecast information, recent activity, and Otis advice when data is available."),
    "customer": ("Customers", "/customer", "View and manage customer names, emails, phone numbers, company details, addresses, status, notes, and available customer history."),
    "invoice": ("Invoices", "/invoice", "Create and review invoices with invoice number, customer, item description, dates, amount, status, and notes. Otis can summarise paid, pending, and overdue amounts."),
    "financial management": ("Financial Management", "/items", "Manage products and services, expenses, investments, recurring payments, money-out records, and loans and lending."),
    "money management": ("Financial Management", "/items", "Manage products and services, expenses, investments, recurring payments, money-out records, and loans and lending."),
    "inventory": ("Inventory and Products", "/items", "Manage products and stock records inside the Financial Management workspace, including SKU, category, supplier, quantity, low-stock level, cost price, and selling price."),
    "lead": ("AI Lead Finder", "/ai-leads", "Manage potential customers and saved lead details such as company, industry, location, website, email, phone, contact person, source, status, score, and notes."),
    "company profile": ("Company Profile", "/company-setup", "Manage company name, industry, specialisation, description, services/products, contact details, website, address, city, country, and logo."),
    "help support": ("Help & Support", "/help-support", "Submit a support request. For technical troubleshooting, provide the exact error and the page/action that caused it. Never share passwords or API keys."),
    "settings": ("Settings", "/settings", "Manage available preferences, including invoice payment terms and payment details where configured."),
    "otis": ("Otis Business Advisor", "/", "Otis can summarise recorded revenue, expenses, invoices, customers, leads, cash flow, forecasts, and business indicators. Its answers depend on the saved data and implemented features; it must not invent missing facts."),
}



# 15. OTIS AI — KNOWLEDGE FILES AND DATABASE RECORD SEARCH

def _otis_norm(value):
    value = str(value or "").lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9@._+\-\s]", " ", value)).strip()

def _otis_knowledge_answer(message):
    q = _otis_norm(message)

    
    developer_questions = (
        "who is your developer", "who developed you", "who created you",
        "who built you", "who is your creator", "tell me about prince",
        "who is prince masimba", "what do you know about prince",
        "what is the name of your developer", "how old is prince",
        "how old is your developer", "who is the founder",
        "who made altair", "who founded skies altair"
    )
    if any(phrase in q for phrase in developer_questions) or q in {"prince", "prince masimba"}:
        return (
            "MY DEVELOPER — PRINCE MASIMBA\n\n"
            "Prince Masimba is the developer behind Altair Business Suite and the person building Skies Altair Technologies. "
            "He is 22, a business-minded young software developer, and is pursuing a BTech in Computer Engineering. "
            "He focuses on turning practical business problems into useful digital products.\n\n"
            "His publicly shared professional interests and work include:\n"
            "• Web development, from standard business websites to e-commerce platforms.\n"
            "• AI integration, business intelligence, and the Otis business-advisor assistant.\n"
            "• Database design and business data systems using Python, Flask, and MySQL.\n"
            "• Machine learning, natural-language processing, and practical automation.\n"
            "• Cloud deployment and DevOps learning, including Docker and AWS.\n\n"
            "Skies Altair Technologies provides web development, AI integration, and database-related solutions. "
            "Its working tagline is: ‘Where Intelligence Meets Design.’ I only share the professional details Prince has provided; I do not guess private details or claim achievements that have not been confirmed."
        )
    general_product_question = any(x in q for x in (
        "what can altair", "what can this app", "what features",
        "what is altair business suite", "what can otis do",
        "how do i use altair", "how do i use this app",
        "how does altair work", "show me the app", "help me navigate",
        "where can i find", "which page", "what page",
        "how do i access", "how do i open", "how do i use",
        "how to use", "where is the", "tell me about the ", "explain the "
    ))
    if general_product_question:
        return (
            "I can help you navigate Altair Business Suite and find saved records.\n\n"
            "MAIN AREAS:\n"
            "• Dashboard — business overview and recent activity (/)\n"
            "• Customers — customer records (/customer)\n"
            "• Invoices — billing and payment status (/invoice)\n"
            "• Financial Management — products and services, expenses, investments, recurring payments, money-out records, and loans (/items)\n"
            "• Inventory — products and stock records inside Financial Management\n"
            "• AI Lead Finder — prospects and lead statuses (/ai-leads)\n"
            "• Company Profile — company details (/company-setup)\n"
            "• Help & Support — support requests (/help-support)\n"
            "• Settings — available preferences (/settings)\n\n"
            "Ask me to find a specific invoice, customer, lead, inventory item, expense, investment, or recurring payment."
        )
    
    documentation_cues = (
        "page", "feature", "section", "tab", "where", "how do i",
        "how to", "what is the", "what does the", "explain the",
        "tell me about the", "help me use", "open the"
    )
    if not any(cue in q for cue in documentation_cues):
        return None
    for key in sorted(OTIS_APP_KNOWLEDGE, key=len, reverse=True):
        if key in q:
            title, path, description = OTIS_APP_KNOWLEDGE[key]
            return f"{title}\n\n{description}\n\nOpen this area: {path}\n\nYou can also ask: 'Find {key} [name or number]'."
    return None

def _otis_is_record_search(message):
    q = _otis_norm(message)
    
    if any(word in q for word in (" page", " feature", " section", " tab", "navigate", "menu")):
        return False
    return any(v in q for v in (
        "find ", "search ", "look for ", "look up ", "locate ",
        "show me the record for ", "where is my "
    ))

def _otis_search_records(user_id, message):
    """Search the signed-in user's saved records; all SQL uses parameters."""
    q = _otis_norm(message)
    for phrase in (
        "please", "can you", "could you", "find", "search", "look for",
        "look up", "locate", "show me", "the record for", "where is",
        "my", "the", "invoice", "invoices", "customer", "customers",
        "client", "clients", "lead", "leads", "prospect", "prospects",
        "inventory", "stock", "item", "items", "expense", "expenses",
        "investment", "investments", "recurring payment", "recurring payments",
        "payment", "payments", "for", "named", "called", "number"
    ):
        q = re.sub(r"\b" + re.escape(phrase) + r"\b", " ", q)
    q = re.sub(r"\s+", " ", q).strip(" .?!")
    if not q:
        return "What should I look for? Include a name, invoice number, company, email, item name, or SKU. Example: 'Find invoice INV-1004'."

    term = f"%{q}%"
    specs = [
        ("Invoice", """SELECT invoice_number AS name, CONCAT(COALESCE(customer_name,''),' ',COALESCE(customer_email,''),' ',COALESCE(item_name,'')) AS detail, status, amount, invoice_date AS record_date FROM invoices WHERE user_id=%s AND (invoice_number LIKE %s OR customer_name LIKE %s OR customer_email LIKE %s OR item_name LIKE %s OR status LIKE %s) ORDER BY invoice_date DESC LIMIT 5""", 5),
        ("Customer", """SELECT name, CONCAT(COALESCE(email,''),' ',COALESCE(phone,''),' ',COALESCE(company_name,''),' ',COALESCE(city,''),' ',COALESCE(country,'')) AS detail, status, total_spent AS amount, created_at AS record_date FROM customers WHERE user_id=%s AND (name LIKE %s OR email LIKE %s OR phone LIKE %s OR company_name LIKE %s OR city LIKE %s OR country LIKE %s) ORDER BY id DESC LIMIT 5""", 6),
        ("Lead", """SELECT company_name AS name, CONCAT(COALESCE(contact_person,''),' ',COALESCE(email,''),' ',COALESCE(phone,''),' ',COALESCE(location,''),' ',COALESCE(industry,'')) AS detail, lead_status AS status, lead_score AS amount, NULL AS record_date FROM leads WHERE user_id=%s AND (company_name LIKE %s OR contact_person LIKE %s OR email LIKE %s OR phone LIKE %s OR location LIKE %s OR industry LIKE %s) ORDER BY id DESC LIMIT 5""", 6),
        ("Inventory item", """SELECT item_name AS name, CONCAT(COALESCE(sku,''),' ',COALESCE(category,''),' ',COALESCE(supplier,''),' ',COALESCE(description,'')) AS detail, status, quantity AS amount, NULL AS record_date FROM inventory WHERE user_id=%s AND (item_name LIKE %s OR sku LIKE %s OR category LIKE %s OR supplier LIKE %s OR description LIKE %s) ORDER BY id DESC LIMIT 5""", 5),
        ("Expense", """SELECT expense_name AS name, CONCAT(COALESCE(category,''),' ',COALESCE(description,'')) AS detail, payment_method AS status, amount, expense_date AS record_date FROM expenses WHERE user_id=%s AND (expense_name LIKE %s OR category LIKE %s OR description LIKE %s) ORDER BY expense_date DESC LIMIT 5""", 3),
        ("Investment", """SELECT investment_name AS name, CONCAT(COALESCE(category,''),' ',COALESCE(description,'')) AS detail, status, amount, investment_date AS record_date FROM investments WHERE user_id=%s AND (investment_name LIKE %s OR category LIKE %s OR description LIKE %s) ORDER BY investment_date DESC LIMIT 5""", 3),
        ("Recurring payment", """SELECT payment_name AS name, CONCAT(COALESCE(category,''),' ',COALESCE(frequency,''),' ',COALESCE(description,'')) AS detail, status, amount, next_payment_date AS record_date FROM recurring_payments WHERE user_id=%s AND (payment_name LIKE %s OR category LIKE %s OR frequency LIKE %s OR description LIKE %s) ORDER BY next_payment_date ASC LIMIT 5""", 4),
    ]
    db = cursor = None
    results = []
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        for label, sql, field_count in specs:
            cursor.execute(sql, tuple([user_id] + [term] * field_count))
            for row in cursor.fetchall() or []:
                results.append((label, row))
                if len(results) >= 12:
                    break
            if len(results) >= 12:
                break
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    if not results:
        return f"I couldn't find a saved record matching '{q}'. Try a shorter name, invoice number, email, company name, or SKU. I only search records already saved in your account."
    output = [f"Saved records matching '{q}':"]
    for label, row in results:
        detail = str(row.get("detail") or "").strip()
        status = str(row.get("status") or "").strip()
        amount = row.get("amount")
        dt = row.get("record_date")
        extra = f", status: {status}" if status else ""
        if amount is not None and label in {"Invoice", "Expense", "Investment", "Recurring payment"}:
            try:
                extra += f", amount: {float(amount):,.2f}"
            except (TypeError, ValueError):
                pass
        if dt:
            extra += f", date: {dt}"
        if detail:
            extra += f", details: {detail[:120]}"
        output.append(f"• {label}: {row.get('name') or 'Unnamed'}{extra}")
    output.append("\nSearch was limited to records belonging to your signed-in account.")
    return "\n".join(output)



@app.route("/api/ai/chat", methods=["POST"])


# 16. OTIS AI CHAT API

def altair_ai_chat():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "Please login first."}), 401

    user_id = session["user_id"]
    try:
        body = request.get_json(silent=True) or {}
        message = str(body.get("message", "")).strip()
        if not message:
            return jsonify({"success": False, "message": "Please enter a question."}), 400
        if len(message) > 3000:
            return jsonify({"success": False, "message": "Please keep your message under 3,000 characters."}), 400

        if _otis_is_record_search(message):
            reply = _otis_search_records(user_id, message)
            return jsonify({"success": True, "reply": reply, "intent": "record_search", "confidence": 100.0})

        knowledge_reply = _otis_knowledge_answer(message)
        if knowledge_reply:
            return jsonify({"success": True, "reply": knowledge_reply, "intent": "app_knowledge", "confidence": 100.0})

        
        understanding = understand_altair_question(message)
        intent = understanding.get("intent", "unknown")
        confidence = float(understanding.get("confidence", 0) or 0)

        if intent == "greeting":
            hour = datetime.now().hour
            if 5 <= hour < 12:
                time_greeting = "Good morning"
            elif 12 <= hour < 17:
                time_greeting = "Good afternoon"
            else:
                time_greeting = "Good evening"
            return jsonify({
                "success": True,
                "reply": f"{time_greeting}! 👋 I'm Otis, your business advisor. I can help you understand business health, revenue, cash flow, expenses, invoices, customers, lead conversion, and practical next steps. What would you like to look at?",
                "intent": intent,
                "confidence": confidence,
            })

        if intent == "thanks":
            return jsonify({
                "success": True,
                "reply": "You're welcome! I'm here whenever you want to review your numbers or work through a business question.",
                "intent": intent,
                "confidence": confidence,
            })

        
        if intent in {"help", "troubleshooting"}:
            reply = altair_response_engine(intent, {}, {})
            return jsonify({"success": True, "reply": reply, "intent": intent, "confidence": round(confidence, 2)})

        if intent == "unknown":
            reply = (
                "I want to make sure I understand what you mean rather than give you a made-up answer. "
                "Could you rephrase the question or tell me which part of the business you mean?\n\n"
                "I can help with:\n"
                "• Business health and the biggest risks\n"
                "• Revenue, expenses, and cash flow\n"
                "• Paid, pending, and overdue invoices\n"
                "• Customer and lead performance\n"
                "• Why leads may not be converting\n"
                "• Revenue forecasting and practical recommendations\n\n"
                "If you mean an application error, paste the exact error message and tell me which page produced it."
            )
            return jsonify({"success": True, "reply": reply, "intent": "unknown", "confidence": round(confidence, 2)})

        
        
        business_data = get_business_ai_data(user_id)
        analysis = generate_business_advice(business_data)

        reply = altair_response_engine(intent, business_data, analysis)
        return jsonify({
            "success": True,
            "reply": reply,
            "intent": intent,
            "confidence": round(confidence, 2),
        })

    except PermissionError as exc:
        print("ALTAIR AI ACCESS CHECK:", exc)
        return jsonify({"success": False, "message": "Your account does not have an accessible company profile. Please check your company setup."}), 403
    except Exception as exc:
        print("ALTAIR AI CHAT ERROR:", exc)
        return jsonify({"success": False, "message": "Otis could not process your question right now. Please try again; if it continues, share the server error log without passwords or API keys."}), 500





@app.route("/api/ai/business-insights", methods=["GET"])


# 17. OTIS AI BUSINESS INSIGHTS API

def api_business_insights():

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        
        
        

        business_data = get_business_ai_data(user_id)

        analysis = generate_business_advice(
            business_data
        )

        ai_text = altair_business_summary(
            business_data,
            analysis
        )

        
        
        

        invoice_data = (
            business_data.get("invoices", {})
            or {}
        )

        analysis["total_invoices"] = int(
            invoice_data.get("total", 0) or 0
        )

        analysis["paid_invoices"] = int(
            invoice_data.get("paid_count", 0) or 0
        )

        analysis["pending_invoices"] = int(
            invoice_data.get("pending_count", 0) or 0
        )

        analysis["overdue_invoices"] = int(
            invoice_data.get("overdue_count", 0) or 0
        )

        
        
        

        db = get_db_connection()

        cursor = db.cursor(
            dictionary=True
        )

        
        
        
        loan_dashboard_stats = {"pending_count": 0, "overdue_count": 0, "pending_amount": 0.0, "overdue_amount": 0.0, "interest_collected": 0.0}
        try:
            cursor.execute("""
                SELECT
                    COALESCE(SUM(CASE WHEN COALESCE(total_outstanding, 0) > 0
                        AND (next_payment_date IS NULL OR next_payment_date >= CURRENT_DATE())
                        AND loan_status IN ('Active','Approved','Overdue') THEN 1 ELSE 0 END), 0) AS pending_count,
                    COALESCE(SUM(CASE WHEN COALESCE(total_outstanding, 0) > 0
                        AND next_payment_date < CURRENT_DATE() THEN 1 ELSE 0 END), 0) AS overdue_count,
                    COALESCE(SUM(CASE WHEN COALESCE(total_outstanding, 0) > 0
                        AND (next_payment_date IS NULL OR next_payment_date >= CURRENT_DATE())
                        AND loan_status IN ('Active','Approved','Overdue') THEN total_outstanding ELSE 0 END), 0) AS pending_amount,
                    COALESCE(SUM(CASE WHEN COALESCE(total_outstanding, 0) > 0
                        AND next_payment_date < CURRENT_DATE() THEN total_outstanding ELSE 0 END), 0) AS overdue_amount
                FROM business_loans
                WHERE user_id = %s
            """, (user_id,))
            loan_dashboard_stats.update(cursor.fetchone() or {})
            cursor.execute("""
                SELECT COALESCE(SUM(amount_received),0) AS repayments_received,
                       COALESCE(SUM(principal_paid),0) AS principal_recovered,
                       COALESCE(SUM(interest_paid),0) AS interest_collected
                FROM business_loan_repayments WHERE user_id=%s
            """, (user_id,))
            loan_dashboard_stats.update(cursor.fetchone() or {})
        except Exception as loan_dashboard_error:
            print("LOAN DASHBOARD COUNTS NOT AVAILABLE:", loan_dashboard_error)

        analysis["pending_loan_count"] = int(loan_dashboard_stats.get("pending_count", 0) or 0)
        analysis["overdue_loan_count"] = int(loan_dashboard_stats.get("overdue_count", 0) or 0)
        analysis["pending_loan_amount"] = float(loan_dashboard_stats.get("pending_amount", 0) or 0)
        analysis["overdue_loan_amount"] = float(loan_dashboard_stats.get("overdue_amount", 0) or 0)
        analysis["interest_collected_from_loans"] = float(loan_dashboard_stats.get("interest_collected", 0) or 0)
        analysis["loan_repayments_received"] = float(loan_dashboard_stats.get("repayments_received", 0) or 0)
        analysis["loan_principal_recovered"] = float(loan_dashboard_stats.get("principal_recovered", 0) or 0)
        analysis["pending_invoices"] += analysis["pending_loan_count"]
        analysis["overdue_invoices"] += analysis["overdue_loan_count"]

        
        
        

        cursor.execute("""
            SELECT
                DATE_FORMAT(
                    invoice_date,
                    '%Y-%m'
                ) AS month,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Paid'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS revenue

            FROM invoices

            WHERE user_id = %s

            AND invoice_date >= DATE_SUB(
                CURDATE(),
                INTERVAL 11 MONTH
            )

            GROUP BY DATE_FORMAT(
                invoice_date,
                '%Y-%m'
            )

            ORDER BY month ASC

        """, (user_id,))

        revenue_rows = (
            cursor.fetchall() or []
        )

        
        
        loan_interest_rows = []
        try:
            cursor.execute("""
                SELECT DATE_FORMAT(payment_date, '%Y-%m') AS month,
                       COALESCE(SUM(interest_paid), 0) AS interest_income
                FROM business_loan_repayments
                WHERE user_id = %s
                  AND payment_date >= DATE_SUB(CURDATE(), INTERVAL 11 MONTH)
                GROUP BY DATE_FORMAT(payment_date, '%Y-%m')
            """, (user_id,))
            loan_interest_rows = cursor.fetchall() or []
        except Exception as loan_income_error:
            print("LOAN INTEREST REVENUE NOT INCLUDED:", loan_income_error)

        
        
        

        cursor.execute("""
            SELECT
                DATE_FORMAT(
                    expense_date,
                    '%Y-%m'
                ) AS month,

                COALESCE(
                    SUM(amount),
                    0
                ) AS expenses

            FROM expenses

            WHERE user_id = %s

            AND expense_date >= DATE_SUB(
                CURDATE(),
                INTERVAL 11 MONTH
            )

            GROUP BY DATE_FORMAT(
                expense_date,
                '%Y-%m'
            )

            ORDER BY month ASC

        """, (user_id,))

        expense_rows = (
            cursor.fetchall() or []
        )

        
        
        

        revenue_by_month = {
            str(row["month"]): float(
                row.get("revenue", 0) or 0
            )
            for row in revenue_rows
            if row.get("month")
        }

        expenses_by_month = {
            str(row["month"]): float(
                row.get("expenses", 0) or 0
            )
            for row in expense_rows
            if row.get("month")
        }

        for row in loan_interest_rows:
            key = str(row.get("month") or "")
            if key:
                revenue_by_month[key] = revenue_by_month.get(key, 0.0) + float(row.get("interest_income", 0) or 0)


        
        
        

        now = datetime.now()

        chart_labels = []
        revenue_history = []
        expense_history = []
        profit_history = []

        for offset in range(11, -1, -1):

            month_index = (
                now.year * 12
                + now.month
                - 1
            ) - offset

            year = month_index // 12

            month_number = (
                month_index % 12
            ) + 1

            month_key = (
                f"{year:04d}-{month_number:02d}"
            )

            month_date = datetime(
                year,
                month_number,
                1
            )

            revenue_value = round(
                revenue_by_month.get(
                    month_key,
                    0.0
                ),
                2
            )

            expense_value = round(
                expenses_by_month.get(
                    month_key,
                    0.0
                ),
                2
            )

            profit_value = round(
                revenue_value - expense_value,
                2
            )

            chart_labels.append(
                month_date.strftime("%b %Y")
            )

            revenue_history.append(
                revenue_value
            )

            expense_history.append(
                expense_value
            )

            profit_history.append(
                profit_value
            )

        
        
        

        analysis["chart_labels"] = (
            chart_labels
        )

        analysis["revenue_history"] = (
            revenue_history
        )

        analysis["expense_history"] = (
            expense_history
        )

        analysis["profit_history"] = (
            profit_history
        )

        
        
        

        cursor.execute("""
            SELECT
                customer_name AS party,

                invoice_number AS reference,

                amount,

                status,

                invoice_date AS transaction_date

            FROM invoices

            WHERE user_id = %s

            ORDER BY
                invoice_date DESC,
                id DESC

            LIMIT 8

        """, (user_id,))

        invoice_transactions = (
            cursor.fetchall() or []
        )

        
        
        

        cursor.execute("""
            SELECT
                expense_name AS party,

                category AS reference,

                amount,

                'Expense' AS status,

                expense_date AS transaction_date

            FROM expenses

            WHERE user_id = %s

            ORDER BY
                expense_date DESC,
                id DESC

            LIMIT 8

        """, (user_id,))

        expense_transactions = (
            cursor.fetchall() or []
        )

        
        
        loan_transactions = []
        try:
            cursor.execute("""
                SELECT l.borrower_name AS party,
                       CONCAT('Loan repayment · ', COALESCE(l.loan_number, CONCAT('#', l.id))) AS reference,
                       COALESCE(r.amount_received, r.amount_paid, 0) AS amount,
                       'Loan repayment' AS status,
                       r.payment_date AS transaction_date
                FROM business_loan_repayments r
                INNER JOIN business_loans l ON l.id = r.loan_id AND l.user_id = r.user_id
                WHERE r.user_id = %s
                ORDER BY r.payment_date DESC, r.id DESC
                LIMIT 8
            """, (user_id,))
            loan_transactions = cursor.fetchall() or []
        except Exception as loan_activity_error:
            print("LOAN REPAYMENT ACTIVITY NOT INCLUDED:", loan_activity_error)

        
        

        transactions = []

        for row in (
            invoice_transactions
            + expense_transactions
            + loan_transactions
        ):

            transaction_date = row.get(
                "transaction_date"
            )

            transactions.append({

                "party": str(
                    row.get("party")
                    or "Business transaction"
                ),

                "reference": str(
                    row.get("reference")
                    or "—"
                ),

                "amount": round(
                    float(
                        row.get("amount", 0)
                        or 0
                    ),
                    2
                ),

                "status": str(
                    row.get("status")
                    or "Recorded"
                ),

                "transaction_date": (
                    transaction_date.isoformat()
                    if transaction_date
                    else ""
                )

            })

        
        transactions.sort(
            key=lambda item: (
                item["transaction_date"]
            ),
            reverse=True
        )

        analysis["recent_transactions"] = (
            transactions[:8]
        )

        
        
        

        return jsonify({

            "success": True,

            "analysis": analysis,

            "ai_advice": ai_text

        })

    except Exception as e:

        print(
            "ALTAIR BUSINESS INSIGHTS ERROR:",
            e
        )

        return jsonify({

            "success": False,

            "message": (
                "Otis could not load your "
                "business insights. Check "
                "the Flask console for the "
                "actual error."
            )

        }), 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()















@app.route("/help-support", methods=["GET", "POST"])


# 18. HELP AND SUPPORT

def help_support():
    """Help centre and user-owned support tickets."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]
    db = None
    cursor = None
    company = None
    tickets = []

    
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS support_tickets (
                id BIGINT NOT NULL AUTO_INCREMENT PRIMARY KEY,
                ticket_number VARCHAR(32) NOT NULL UNIQUE,
                user_id BIGINT NOT NULL,
                company_id BIGINT NULL,
                subject VARCHAR(180) NOT NULL,
                category VARCHAR(60) NOT NULL,
                priority VARCHAR(20) NOT NULL DEFAULT 'Normal',
                description TEXT NOT NULL,
                contact_email VARCHAR(255) NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Open',
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_support_user_created (user_id, created_at),
                INDEX idx_support_status (status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)

        cursor.execute("""
            SELECT * FROM companies WHERE user_id = %s LIMIT 1
        """, (user_id,))
        company = cursor.fetchone()

        if not company:
            if request.method == "POST":
                flash("Please complete your company profile before submitting a support ticket.", "warning")
            else:
                return redirect(url_for("company_setup"))

        if request.method == "POST":
            subject = (request.form.get("subject") or "").strip()
            category = (request.form.get("category") or "General Enquiry").strip()
            priority = (request.form.get("priority") or "Normal").strip()
            description = (request.form.get("description") or "").strip()
            contact_email = (request.form.get("contact_email") or session.get("user_email") or "").strip()

            allowed_categories = {
                "Technical Issue", "Account & Login", "Billing", "AI Features",
                "Customers & Invoices", "Data & Reports", "General Enquiry", "Security Concern"
            }
            allowed_priorities = {"Low", "Normal", "High", "Urgent"}

            if not company:
                pass
            elif not subject or not description:
                flash("Please enter both a subject and a description.", "error")
            elif len(subject) > 180:
                flash("The subject must be 180 characters or fewer.", "error")
            elif len(description) > 12000:
                flash("Please keep the description under 12,000 characters.", "error")
            elif category not in allowed_categories or priority not in allowed_priorities:
                flash("Please choose a valid category and priority.", "error")
            elif len(contact_email) > 255:
                flash("Please enter a valid contact email address.", "error")
            else:
                
                cursor.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM support_tickets")
                next_id_row = cursor.fetchone() or {}
                ticket_number = "ALT-" + datetime.now().strftime("%y%m%d") + "-" + str(next_id_row.get("next_id", 1)).zfill(5)
                company_id = company.get("id") if company else None
                cursor.execute("""
                    INSERT INTO support_tickets
                        (ticket_number, user_id, company_id, subject, category, priority,
                         description, contact_email, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, 'Open')
                """, (ticket_number, user_id, company_id, subject, category, priority,
                      description, contact_email or None))
                db.commit()
                flash("Support ticket " + ticket_number + " was submitted successfully.", "success")
                return redirect(url_for("help_support", _anchor="my-tickets"))

        
        cursor.execute("""
            SELECT ticket_number, subject, category, priority, description,
                   contact_email, status, created_at, updated_at
            FROM support_tickets
            WHERE user_id = %s
            ORDER BY created_at DESC
            LIMIT 50
        """, (user_id,))
        tickets = cursor.fetchall() or []

    except Exception as exc:
        if db:
            try:
                db.rollback()
            except Exception:
                pass
        app.logger.exception("Help & Support page failed")
        flash("The Help & Support service could not load right now. Please try again later.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    return render_template(
        "help_support.html",
        company=company,
        tickets=tickets,
        user_name=session.get("user_name"),
        user_email=session.get("user_email"),
    )

@app.route("/")


# 19. MAIN DASHBOARD

def dashboard():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor(
            dictionary=True
        )

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    if company is None:

        return redirect(
            url_for("company_setup")
        )

    
    show_workspace_loader = session.pop("show_workspace_loader", False)

    return render_template(
        "dashboard.html",

        show_workspace_loader=show_workspace_loader,

        company=company,

        user_name=session.get(
            "user_name"
        ),

        user_email=session.get(
            "user_email"
        )
    )

# 20. EMPLOYEES, DOCUMENTS, NOTIFICATIONS AND INTEGRATIONS HELPERS

def ensure_business_management_tables(cursor):
    return


def ensure_billing_tables(cursor):
    return


def get_company_context_or_redirect():
    """Return the signed-in user's company, or send them to setup."""
    if not session.get("user_id"):
        return None, redirect(url_for("login"))

    db = get_db_connection()
    cur = db.cursor(dictionary=True)

    try:
        cur.execute(
            "SELECT * FROM companies WHERE user_id=%s LIMIT 1",
            (session["user_id"],)
        )
        company = cur.fetchone()

    finally:
        cur.close()
        db.close()

    if not company:
        return None, redirect(url_for("company_setup"))

    return company, None



# FACEBOOK ANALYTICS - CONNECTION AND DATABASE


def facebook_token_cipher():
    encryption_key = os.environ.get("META_TOKEN_ENCRYPTION_KEY", "").strip()

    if not encryption_key:
        raise RuntimeError("META_TOKEN_ENCRYPTION_KEY is missing.")

    return Fernet(encryption_key.encode())











def ensure_facebook_tables(cur):

    cur.execute("""
        CREATE TABLE IF NOT EXISTS abs_facebook_pages (
            id BIGINT NOT NULL AUTO_INCREMENT,
            user_id BIGINT NOT NULL,
            company_id BIGINT NOT NULL,

           page_id VARCHAR(100) NOT NULL,
            page_name VARCHAR(255) NOT NULL,
            page_url TEXT,

            page_category VARCHAR(255),
            page_username VARCHAR(255),
            page_about TEXT,
            page_website TEXT,
            page_followers_count BIGINT DEFAULT 0,
            page_fan_count BIGINT DEFAULT 0,
            page_picture_url TEXT,
            page_cover_url TEXT,
            page_verification_status VARCHAR(100),

            page_access_token MEDIUMTEXT,
            connection_status VARCHAR(40) DEFAULT 'connected',

            is_selected TINYINT(1) DEFAULT 0,

            last_synced_at DATETIME NULL,

            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP,

            PRIMARY KEY (id),

            UNIQUE KEY uq_facebook_company_page (
                company_id,
                page_id
            ),

            INDEX idx_facebook_company (
                user_id,
                company_id
            )
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)


def facebook_redirect_uri():

    configured_uri = os.environ.get(
        "META_REDIRECT_URI", ""
    ).strip()

    if configured_uri:
        return configured_uri

    return url_for(
        "facebook_oauth_callback",
        _external=True
    )


def facebook_graph_request(endpoint, access_token, params=None):

    api_version = META_GRAPH_API_VERSION

    request_params = dict(params or {})
    request_params["access_token"] = access_token

    response = requests.get(
        f"https://graph.facebook.com/{api_version}/{endpoint}",
        params=request_params,
        timeout=30
    )

    try:
        payload = response.json()
    except ValueError:
        raise RuntimeError("Facebook returned an unreadable response.")

    if response.status_code >= 400 or payload.get("error"):

        error = payload.get("error", {})

        raise RuntimeError(
            error.get("message", "Facebook API request failed.")
        )

    return payload



# FACEBOOK OAUTH - START CONNECTION


@app.route("/facebook-analytics/connect")
def facebook_oauth_start():

    company, response = get_company_context_or_redirect()

    if response:
        return response

    app_id = os.environ.get("META_APP_ID", "").strip()

    if not app_id:
        _flask_flash(
            "Facebook App ID is not configured.",
            "error"
        )

        return redirect(url_for("facebook_analytics"))

    state = secrets.token_urlsafe(32)

    session["facebook_oauth_state"] = state
    session["facebook_oauth_company"] = company["id"]

    redirect_uri = facebook_redirect_uri()

    parameters = {
        "client_id": app_id,
        "redirect_uri": redirect_uri,
        "state": state,
        "response_type": "code",
        "scope": ",".join([
            "pages_show_list",
            "pages_read_engagement",
            "read_insights"
        ])
    }

    login_url = (
        f"https://www.facebook.com/"
        f"{META_GRAPH_API_VERSION}/dialog/oauth?"
        f"{urlencode(parameters)}"
    )

    return redirect(login_url)



# FACEBOOK OAUTH - CALLBACK


@app.route("/facebook-analytics/callback")
def facebook_oauth_callback():

    company, response = get_company_context_or_redirect()

    if response:
        return response

    returned_state = request.args.get("state", "")
    saved_state = session.pop("facebook_oauth_state", "")

    saved_company = session.pop("facebook_oauth_company", None)

    if (
        not saved_state
        or not returned_state
        or not secrets.compare_digest(saved_state, returned_state)
        or str(saved_company) != str(company["id"])
    ):

        abort(403)

    if request.args.get("error"):

        _flask_flash(
            "Facebook connection was cancelled or denied.",
            "error"
        )

        return redirect(url_for("facebook_analytics"))

    authorization_code = request.args.get("code", "")

    if not authorization_code:

        _flask_flash(
            "Facebook did not return an authorization code.",
            "error"
        )

        return redirect(url_for("facebook_analytics"))

    app_id = os.environ.get("META_APP_ID", "").strip()
    app_secret = os.environ.get("META_APP_SECRET", "").strip()

    if not app_id or not app_secret:

        _flask_flash(
            "Meta App credentials are missing.",
            "error"
        )

        return redirect(url_for("facebook_analytics"))

    redirect_uri = facebook_redirect_uri()

    try:

        # Exchange authorization code for a user token.

        token_response = requests.get(
            f"https://graph.facebook.com/"
            f"{META_GRAPH_API_VERSION}/oauth/access_token",

            params={
                "client_id": app_id,
                "client_secret": app_secret,
                "redirect_uri": redirect_uri,
                "code": authorization_code
            },

            timeout=30
        )

        token_data = token_response.json()

        if token_response.status_code >= 400 or "access_token" not in token_data:

            raise RuntimeError("Facebook authorization failed.")

        short_token = token_data["access_token"]

        # Exchange for a long-lived user token.

        long_response = requests.get(
            f"https://graph.facebook.com/"
            f"{META_GRAPH_API_VERSION}/oauth/access_token",

            params={
                "grant_type": "fb_exchange_token",
                "client_id": app_id,
                "client_secret": app_secret,
                "fb_exchange_token": short_token
            },

            timeout=30
        )

        long_data = long_response.json()

        if long_response.status_code >= 400 or "access_token" not in long_data:

            raise RuntimeError(
                "Could not exchange the Facebook token."
            )

        user_token = long_data["access_token"]

        # Retrieve Pages the user can manage.

        pages_data = facebook_graph_request("me/accounts",user_token,
        {
        "fields": (
            "id,name,access_token,tasks,link,"
            "category,username,about,website,"
            "followers_count,fan_count,"
            "picture{url},cover,verification_status"
        ),
        "limit": 100
        }
    )

        available_pages = pages_data.get("data", [])

        db = get_db_connection()
        cur = db.cursor(dictionary=True)

        try:

            ensure_facebook_tables(cur)

            cipher = facebook_token_cipher()

            saved_count = 0

            for page in available_pages:

                page_id = str(page.get("id", "")).strip()
                page_name = str(page.get("name", "")).strip()
                page_token = page.get("access_token")

                tasks = page.get("tasks", [])

                if (
                    not page_id
                    or not page_name
                    or not page_token
                    or "ANALYZE" not in tasks
                ):
                    continue

                encrypted_token = cipher.encrypt(
                    page_token.encode()
                ).decode()

                page_url = page.get("link") or (
                    f"https://www.facebook.com/{page_id}"
                )

                # Retrieve additional Facebook Page information
                try:
                    page_details = facebook_graph_request(
                        page_id,
                        page_token,
                        {
                            "fields": (
                                "category,username,about,website,"
                                "followers_count,fan_count,"
                                "picture{url},cover,verification_status"
                            )
                        }
                    )
                except Exception as page_error:
                    print(
                        "FACEBOOK PAGE DETAILS ERROR:",
                        str(page_error)
                    )
                    page_details = {}

                picture_data = page_details.get("picture", {})
                picture_data = picture_data.get("data", {})

                cover_data = page_details.get("cover", {})


                cur.execute("""
                    INSERT INTO abs_facebook_pages (
                        user_id,
                        company_id,
                        page_id,
                        page_name,
                        page_url,
                        page_access_token,
                        connection_status,
                        page_category,
                        page_username,
                        page_about,
                        page_website,
                        page_followers_count,
                        page_fan_count,
                        page_picture_url,
                        page_cover_url,
                        page_verification_status
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, 'connected',
                        %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    ON DUPLICATE KEY UPDATE
                        user_id = VALUES(user_id),
                        page_name = VALUES(page_name),
                        page_url = VALUES(page_url),
                        page_access_token = VALUES(page_access_token),
                        connection_status = 'connected',
                        page_category = VALUES(page_category),
                        page_username = VALUES(page_username),
                        page_about = VALUES(page_about),
                        page_website = VALUES(page_website),
                        page_followers_count = VALUES(page_followers_count),
                        page_fan_count = VALUES(page_fan_count),
                        page_picture_url = VALUES(page_picture_url),
                        page_cover_url = VALUES(page_cover_url),
                        page_verification_status = VALUES(page_verification_status)
                """, (
                    session["user_id"],
                    company["id"],
                    page_id,
                    page_name,
                    page_url,
                    encrypted_token,
                    page_details.get("category"),
                    page_details.get("username"),
                    page_details.get("about"),
                    page_details.get("website"),
                    page_details.get("followers_count"),
                    page_details.get("fan_count"),
                    picture_data.get("url"),
                    cover_data.get("source"),
                    str(page_details.get("verification_status", ""))
                ))
                

                saved_count += 1

            db.commit()

        finally:

            cur.close()
            db.close()

        if saved_count:

            _flask_flash(
                f"{saved_count} Facebook Page(s) connected successfully.",
                "success"
            )

        else:

            _flask_flash(
                "No Pages with the required ANALYZE permission were found.",
                "warning"
            )

    except Exception as exc:

        print(
            "FACEBOOK CONNECTION ERROR:",
            type(exc).__name__,
            str(exc)
        )

        _flask_flash(
            "Facebook connection failed. Check your Meta permissions and configuration.",
            "error"
        )

    return redirect(url_for("facebook_analytics"))



# FACEBOOK ANALYTICS - SELECT PAGE


@app.route("/facebook-analytics/select-page", methods=["POST"])
def facebook_page_select():

    company, response = get_company_context_or_redirect()

    if response:
        return response

    try:
        page_connection_id = int(
            request.form.get("page_connection_id", "0")
        )
    except (TypeError, ValueError):
        page_connection_id = 0

    db = get_db_connection()
    cur = db.cursor(dictionary=True)

    try:

        ensure_facebook_tables(cur)

        cur.execute("""
            SELECT id
            FROM abs_facebook_pages
            WHERE id=%s
              AND user_id=%s
              AND company_id=%s
              AND connection_status='connected'
            LIMIT 1
        """, (
            page_connection_id,
            session["user_id"],
            company["id"]
        ))

        page = cur.fetchone()

        if not page:

            _flask_flash(
                "Please select a valid connected Facebook Page.",
                "error"
            )

            return redirect(url_for("facebook_analytics"))

        cur.execute("""
            UPDATE abs_facebook_pages
            SET is_selected = CASE
                WHEN id=%s THEN 1
                ELSE 0
            END
            WHERE user_id=%s
              AND company_id=%s
        """, (
            page_connection_id,
            session["user_id"],
            company["id"]
        ))

        db.commit()

        _flask_flash(
            "Facebook Page selected successfully.",
            "success"
        )

    finally:

        cur.close()
        db.close()

    return redirect(url_for("facebook_analytics"))



# FACEBOOK ANALYTICS - DISCONNECT PAGE


@app.route("/facebook-analytics/disconnect", methods=["POST"])
def facebook_page_disconnect():

    company, response = get_company_context_or_redirect()

    if response:
        return response

    try:
        page_connection_id = int(
            request.form.get("page_connection_id", "0")
        )
    except (TypeError, ValueError):
        page_connection_id = 0

    db = get_db_connection()
    cur = db.cursor(dictionary=True)

    try:

        ensure_facebook_tables(cur)

        cur.execute("""
            UPDATE abs_facebook_pages
            SET
                page_access_token=NULL,
                connection_status='disconnected',
                is_selected=0
            WHERE id=%s
              AND user_id=%s
              AND company_id=%s
        """, (
            page_connection_id,
            session["user_id"],
            company["id"]
        ))

        db.commit()

        _flask_flash(
            "Facebook Page disconnected. Its saved connection record was retained.",
            "success"
        )

    finally:

        cur.close()
        db.close()

    return redirect(url_for("facebook_analytics"))



# FACEBOOK ANALYTICS - MAIN PAGE
@app.route("/facebook-analytics")
def facebook_analytics():

    company, response = get_company_context_or_redirect()
    if response:
        return response

    db = get_db_connection()
    cur = db.cursor(dictionary=True)

    facebook_insights = {
        "labels": [], "reach": [], "engagement": [], "follows": [],
        "reach_total": None, "engagement_total": None,
        "follows_total": None, "available": False
    }
    facebook_sync_error = None

    try:
        ensure_facebook_tables(cur)
        cur.execute("""
            SELECT id, page_id, page_name, page_url, connection_status,
                   is_selected, last_synced_at, created_at,
                   page_category, page_username, page_about, page_website,
                   page_followers_count, page_fan_count, page_picture_url,
                   page_cover_url, page_verification_status, page_access_token
            FROM abs_facebook_pages
            WHERE user_id=%s AND company_id=%s
            ORDER BY is_selected DESC, page_name ASC
        """, (session["user_id"], company["id"]))
        facebook_pages = cur.fetchall()
        selected_page = next((page for page in facebook_pages if page["is_selected"]), None)

        if selected_page and selected_page.get("connection_status") == "connected":
            try:
                cipher = facebook_token_cipher()
                encrypted_token = selected_page.get("page_access_token")
                if not encrypted_token:
                    raise RuntimeError("The saved Facebook Page token is missing. Reconnect this Page.")
                page_token = cipher.decrypt(encrypted_token.encode()).decode()

                # Refresh current Page profile counters and details.
                page_data = facebook_graph_request(
                    selected_page["page_id"], page_token,
                    {"fields": "name,link,category,username,about,website,followers_count,fan_count,picture{url},cover,verification_status"}
                )
                picture = (page_data.get("picture") or {}).get("data") or {}
                cover = page_data.get("cover") or {}
                cur.execute("""
                    UPDATE abs_facebook_pages SET
                        page_name=%s, page_url=%s, page_category=%s,
                        page_username=%s, page_about=%s, page_website=%s,
                        page_followers_count=%s, page_fan_count=%s,
                        page_picture_url=%s, page_cover_url=%s,
                        page_verification_status=%s, last_synced_at=NOW()
                    WHERE id=%s AND user_id=%s AND company_id=%s
                """, (
                    page_data.get("name", selected_page["page_name"]),
                    page_data.get("link", selected_page.get("page_url")),
                    page_data.get("category"), page_data.get("username"),
                    page_data.get("about"), page_data.get("website"),
                    int(page_data["followers_count"]) if page_data.get("followers_count") is not None else None,
                    int(page_data["fan_count"]) if page_data.get("fan_count") is not None else None,
                    picture.get("url"), cover.get("source"),
                    page_data.get("verification_status"), selected_page["id"],
                    session["user_id"], company["id"]
                ))
                db.commit()

                # Fetch supported insights independently so one unavailable metric
                # does not prevent the remaining metrics from being displayed.
                metric_map = {
                    "reach": "page_impressions",
                    "engagement": "page_post_engagements",
                    "follows": "page_daily_follows_unique"
                }
                series = {key: {} for key in metric_map}
                metric_errors = []
                for key, metric_name in metric_map.items():
                    try:
                        result = facebook_graph_request(
                            f"{selected_page['page_id']}/insights",
                            page_token,
                            {"metric": metric_name, "period": "day", "date_preset": "last_7d"}
                        )
                        metric_items = result.get("data") or []
                        if metric_items:
                            for point in metric_items[0].get("values", []):
                                end_time = str(point.get("end_time", ""))[:10]
                                raw_value = point.get("value", 0)
                                if isinstance(raw_value, (int, float)):
                                    series[key][end_time] = raw_value
                    except Exception as metric_error:
                        metric_errors.append(f"{metric_name}: {metric_error}")

                labels = sorted(set().union(*(set(values.keys()) for values in series.values())))
                facebook_insights["labels"] = labels
                for key in metric_map:
                    facebook_insights[key] = [series[key].get(day, 0) for day in labels]
                    if series[key]:
                        facebook_insights[key + "_total"] = sum(
                            value for value in series[key].values() if isinstance(value, (int, float))
                        )
                facebook_insights["available"] = bool(labels)
                if metric_errors and not labels:
                    facebook_sync_error = "Meta did not return Page Insights for this Page. " + " | ".join(metric_errors[:2])
                elif metric_errors:
                    facebook_sync_error = "Some insights are unavailable from Meta for this Page."

                # Refresh the selected page values in the list shown on screen.
                cur.execute("""
                    SELECT id, page_id, page_name, page_url, connection_status,
                           is_selected, last_synced_at, created_at,
                           page_category, page_username, page_about, page_website,
                           page_followers_count, page_fan_count, page_picture_url,
                           page_cover_url, page_verification_status
                    FROM abs_facebook_pages
                    WHERE user_id=%s AND company_id=%s
                    ORDER BY is_selected DESC, page_name ASC
                """, (session["user_id"], company["id"]))
                facebook_pages = cur.fetchall()
                selected_page = next((page for page in facebook_pages if page["is_selected"]), None)

            except Exception as sync_error:
                db.rollback()
                facebook_sync_error = str(sync_error)
                app.logger.warning("FACEBOOK ANALYTICS SYNC ERROR: %s", sync_error)
                # Never show fabricated values; keep the last successfully saved Page data.
                cur.execute("""
                    SELECT id, page_id, page_name, page_url, connection_status,
                           is_selected, last_synced_at, created_at,
                           page_category, page_username, page_about, page_website,
                           page_followers_count, page_fan_count, page_picture_url,
                           page_cover_url, page_verification_status
                    FROM abs_facebook_pages
                    WHERE user_id=%s AND company_id=%s
                    ORDER BY is_selected DESC, page_name ASC
                """, (session["user_id"], company["id"]))
                facebook_pages = cur.fetchall()
                selected_page = next((page for page in facebook_pages if page["is_selected"]), None)

        return _flask_render_template(
            "index.html", active_view="facebook_analytics", company=company,
            facebook_pages=facebook_pages, selected_facebook_page=selected_page,
            facebook_insights=facebook_insights, facebook_sync_error=facebook_sync_error,
            user_name=session.get("user_name"), user_email=session.get("user_email")
        )
    finally:
        cur.close()
        db.close()



# 21. EMPLOYEES AND TEAM MANAGEMENT

@app.route("/employees-team", methods=["GET", "POST"])
def employees_team():
    company, response = get_company_context_or_redirect()

    if response:
        return response

    db = None
    cur = None

    is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

    try:
        db = get_db_connection()
        cur = db.cursor(dictionary=True)

        ensure_business_management_tables(cur)

        if request.method == "POST":

            action = request.form.get("task_action", request.form.get("action", "add_employee"))

            # ADD EMPLOYEE
            if action == "add_employee":

                full_name = request.form.get("full_name", "").strip()
                email = request.form.get("email", "").strip() or None

                if not full_name:
                    if is_ajax:
                        return jsonify({
                            "success": False,
                            "message": "Please enter the employee's name."
                        }), 400

                    flash("Please enter the employee's name.", "error")
                    return redirect(url_for("employees_team"))

                cur.execute("""
                    INSERT INTO abs_employees
                    (
                        user_id,
                        company_id,
                        full_name,
                        email,
                        phone,
                        job_title,
                        department,
                        role,
                        employment_status,
                        start_date,
                        address,
                        emergency_contact,
                        notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                """, (
                    session["user_id"],
                    company["id"],
                    full_name,
                    email,
                    request.form.get("phone", "").strip() or None,
                    request.form.get("job_title", "").strip() or None,
                    request.form.get("department", "").strip() or None,
                    request.form.get("role", "Employee"),
                    request.form.get("employment_status", "Active"),
                    request.form.get("start_date") or None,
                    request.form.get("address", "").strip() or None,
                    request.form.get("emergency_contact", "").strip() or None,
                    request.form.get("notes", "").strip() or None
                ))

                employee_id = cur.lastrowid

                db.commit()

                # RETURN EMPLOYEE DATA WITHOUT REFRESHING
                if is_ajax:
                    return jsonify({
                        "success": True,
                        "message": "Employee added successfully!",
                        "employee": {
                            "id": employee_id,
                            "full_name": full_name,
                            "email": email or "",
                            "phone": request.form.get("phone", "").strip(),
                            "job_title": request.form.get("job_title", "").strip(),
                            "department": request.form.get("department", "").strip(),
                            "role": request.form.get("role", "Employee"),
                            "employment_status": request.form.get("employment_status", "Active"),
                            "start_date": request.form.get("start_date", "")
                        }
                    })

                flash("Employee added successfully!", "success")


            # ADD TASK
            elif action == "add_task":

                title = request.form.get("title", "").strip()
                employee_id = request.form.get("employee_id") or None
                description = request.form.get("description", "").strip() or None
                priority = request.form.get("priority", "Normal")
                due_date = request.form.get("due_date") or None

                is_ajax = request.headers.get("X-Requested-With") == "XMLHttpRequest"

                if not title:
                    message = "Please enter a task title."

                    if is_ajax:
                        return jsonify({"success": False, "message": message}), 400

                    flash(message, "error")
                    return redirect(url_for("employees_team"))

                # VALIDATE EMPLOYEE
                if employee_id:
                    try:
                        employee_id = int(employee_id)

                        cur.execute("""
                            SELECT id
                            FROM abs_employees
                            WHERE id = %s
                            AND user_id = %s
                            AND company_id = %s
                        """, (
                            employee_id,
                            session["user_id"],
                            company["id"]
                        ))

                        if not cur.fetchone():
                            message = "The selected employee could not be found."

                            if is_ajax:
                                return jsonify({"success": False, "message": message}), 400

                            flash(message, "error")
                            return redirect(url_for("employees_team"))

                    except ValueError:
                        message = "Invalid employee selected."

                        if is_ajax:
                            return jsonify({"success": False, "message": message}), 400

                        flash(message, "error")
                        return redirect(url_for("employees_team"))

                # VALIDATE PRIORITY
                if priority not in ("Low", "Normal", "High", "Urgent"):
                    priority = "Normal"

                try:
                    cur.execute("""
                        INSERT INTO abs_employee_tasks
                        (
                            user_id,
                            company_id,
                            employee_id,
                            title,
                            description,
                            priority,
                            status,
                            due_date
                        )
                        VALUES (%s, %s, %s, %s, %s, %s, 'To Do', %s)
                    """, (
                        session["user_id"],
                        company["id"],
                        employee_id,
                        title,
                        description,
                        priority,
                        due_date
                    ))

                    task_id = cur.lastrowid
                    db.commit()

                    app.logger.info("TASK CREATED SUCCESSFULLY: %s", task_id)

                    if is_ajax:
                        return jsonify({
                            "success": True,
                            "message": "Task assigned successfully!",
                            "task": {
                                "id": task_id,
                                "title": title,
                                "description": description or "",
                                "employee_id": employee_id,
                                "priority": priority,
                                "status": "To Do",
                                "due_date": due_date or "",
                                "employee_name": ""
                            }
                        })

                    flash("Task assigned successfully!", "success")

                except Exception:
                    db.rollback()
                    app.logger.exception("TASK INSERT ERROR")

                    if is_ajax:
                        return jsonify({
                            "success": False,
                            "message": "Could not save the task. Please try again."
                        }), 500

                    flash("Could not save the task.", "error")

            # UPDATE TASK
            elif action == "update_task":

                task_id = request.form.get("task_id")
                status = request.form.get("status", "To Do")

                if status not in ("To Do", "In Progress", "Blocked", "Completed"):
                    status = "To Do"

                cur.execute("""
                    UPDATE abs_employee_tasks
                    SET status = %s,
                        completed_at = CASE
                            WHEN %s = 'Completed' THEN NOW()
                            ELSE NULL
                        END
                    WHERE id = %s
                    AND user_id = %s
                    AND company_id = %s
                """, (
                    status,
                    status,
                    task_id,
                    session["user_id"],
                    company["id"]
                ))

                db.commit()

                flash("Task updated successfully!", "success")

            return redirect(url_for("employees_team"))

        # LOAD EMPLOYEES
        cur.execute("""
            SELECT *
            FROM abs_employees
            WHERE user_id = %s
            AND company_id = %s
            ORDER BY created_at DESC
        """, (
            session["user_id"],
            company["id"]
        ))

        employees = cur.fetchall()

        # LOAD TASKS
        cur.execute("""
            SELECT
                t.*,
                e.full_name AS employee_name
            FROM abs_employee_tasks t
            LEFT JOIN abs_employees e
                ON e.id = t.employee_id
            WHERE t.user_id = %s
            AND t.company_id = %s
            ORDER BY
                (t.status = 'Completed'),
                t.due_date IS NULL,
                t.due_date ASC,
                t.created_at DESC
        """, (
            session["user_id"],
            company["id"]
        ))

        tasks = cur.fetchall()

        return _flask_render_template(
            "index.html",
            active_view="employees_team",
            company=company,
            employees=employees,
            tasks=tasks,
            user_name=session.get("user_name"),
            user_email=session.get("user_email")
        )

    except Exception as e:

        if db:
            db.rollback()

        app.logger.exception("EMPLOYEES TEAM ERROR")

        error_number = getattr(e, "errno", None)

        if error_number == 1062:
            error_message = "This email address is already registered for an employee in your company."
        else:
            error_message = "Could not complete the operation. Please try again."

        # RETURN ERRORS AS JSON FOR AJAX REQUESTS
        if is_ajax:
            return jsonify({
                "success": False,
                "message": error_message
            }), 409 if error_number == 1062 else 500

        flash(error_message, "error")
        return redirect(url_for("employees_team"))

    finally:

        if cur:
            cur.close()

        if db:
            db.close()

            


@app.route("/documents-reports", methods=["GET", "POST"])


# 22. DOCUMENTS AND REPORTS

def documents_reports():
    company, response = get_company_context_or_redirect()
    if response:
        return response
    db = get_db_connection()
    cur = db.cursor(dictionary=True)
    try:
        ensure_business_management_tables(cur)
        if request.method == "POST":
            title = request.form.get("title","").strip()
            if title:
                cur.execute("""INSERT INTO abs_documents
                    (user_id,company_id,title,document_type,description,file_url,reference_number,document_date)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (session["user_id"],company["id"],title,
                     request.form.get("document_type","General"),
                     request.form.get("description","").strip() or None,
                     request.form.get("file_url","").strip() or None,
                     request.form.get("reference_number","").strip() or None,
                     request.form.get("document_date") or None))
                db.commit()
                flash("Document record saved.", "success")
            else:
                flash("Enter a document title.", "error")
            return redirect(url_for("documents_reports"))
        cur.execute("SELECT * FROM abs_documents WHERE user_id=%s AND company_id=%s ORDER BY created_at DESC",
                    (session["user_id"],company["id"]))
        documents = cur.fetchall()
        return _flask_render_template("index.html", active_view="documents_reports",
            company=company, documents=documents, user_name=session.get("user_name"),
            user_email=session.get("user_email"))
    finally:
        cur.close()
        db.close()


@app.route("/notifications", methods=["GET", "POST"])


# 23. NOTIFICATIONS

def notifications():
    company, response = get_company_context_or_redirect()
    if response:
        return response
    db = get_db_connection()
    cur = db.cursor(dictionary=True)
    try:
        ensure_business_management_tables(cur)
        if request.method == "POST":
            action = request.form.get("action")
            if action == "mark_read":
                cur.execute("UPDATE abs_notifications SET is_read=1 WHERE id=%s AND user_id=%s AND company_id=%s",
                            (request.form.get("notification_id"),session["user_id"],company["id"]))
            elif action == "mark_all_read":
                cur.execute("UPDATE abs_notifications SET is_read=1 WHERE user_id=%s AND company_id=%s",
                            (session["user_id"],company["id"]))
            db.commit()
            return redirect(url_for("notifications"))

        
        cur.execute("""SELECT id, invoice_number, customer_name, amount, due_date, status
            FROM invoices WHERE user_id=%s AND status IN ('Pending','Overdue') AND due_date IS NOT NULL""",
            (session["user_id"],))
        for inv in cur.fetchall():
            due = inv.get("due_date")
            overdue = due and due < date.today()
            title = ("Invoice overdue: " if overdue else "Invoice awaiting payment: ") + str(inv.get("invoice_number") or inv["id"])
            msg = f"{inv.get('customer_name') or 'Customer'} — amount {inv.get('amount') or 0}; due {due}."
            cur.execute("""SELECT id FROM abs_notifications WHERE user_id=%s AND company_id=%s
                AND source_type='invoice' AND source_id=%s LIMIT 1""",
                (session["user_id"],company["id"],inv["id"]))
            existing_alert = cur.fetchone()
            if existing_alert:
                cur.execute("""UPDATE abs_notifications SET title=%s,message=%s,priority=%s,due_at=%s
                    WHERE id=%s AND user_id=%s AND company_id=%s""",
                    (title,msg,"High" if overdue else "Normal",
                     datetime.combine(due, datetime.min.time()) if due else None,
                     existing_alert["id"],session["user_id"],company["id"]))
            else:
                cur.execute("""INSERT INTO abs_notifications
                    (user_id,company_id,title,message,category,priority,source_type,source_id,due_at)
                    VALUES (%s,%s,%s,%s,'Invoice',%s,'invoice',%s,%s)""",
                    (session["user_id"],company["id"],title,msg,"High" if overdue else "Normal",
                     inv["id"],datetime.combine(due, datetime.min.time()) if due else None))
        
        cur.execute("""SELECT id, loan_number, borrower_name, total_repayable, loan_status,
            first_payment_date FROM business_loans
            WHERE user_id=%s AND loan_status IN ('Pending','Overdue')""", (session["user_id"],))
        for loan in cur.fetchall():
            due = loan.get("first_payment_date")
            overdue = due and due < date.today()
            title = ("Loan repayment overdue: " if overdue else "Loan awaiting action: ") + str(loan.get("loan_number") or loan["id"])
            msg = f"{loan.get('borrower_name') or 'Borrower'} — expected repayment {loan.get('total_repayable') or 0}; due {due or 'date not set'}."
            cur.execute("""SELECT id FROM abs_notifications WHERE user_id=%s AND company_id=%s
                AND source_type='loan' AND source_id=%s LIMIT 1""",
                (session["user_id"],company["id"],loan["id"]))
            existing_alert = cur.fetchone()
            if existing_alert:
                cur.execute("""UPDATE abs_notifications SET title=%s,message=%s,priority=%s,due_at=%s
                    WHERE id=%s AND user_id=%s AND company_id=%s""",
                    (title,msg,"High" if overdue else "Normal",
                     datetime.combine(due, datetime.min.time()) if due else None,
                     existing_alert["id"],session["user_id"],company["id"]))
            else:
                cur.execute("""INSERT INTO abs_notifications
                    (user_id,company_id,title,message,category,priority,source_type,source_id,due_at)
                    VALUES (%s,%s,%s,%s,'Loan',%s,'loan',%s,%s)""",
                    (session["user_id"],company["id"],title,msg,"High" if overdue else "Normal",
                     loan["id"],datetime.combine(due, datetime.min.time()) if due else None))
        
        cur.execute("""SELECT id,title,due_date,status FROM abs_employee_tasks
            WHERE user_id=%s AND company_id=%s AND status <> 'Completed'
            AND due_date IS NOT NULL AND due_date <= CURDATE()""",
            (session["user_id"],company["id"]))
        for task in cur.fetchall():
            task_due = task.get("due_date")
            task_title = ("Task overdue: " if task_due and task_due < date.today() else "Task due today: ") + task["title"]
            cur.execute("""SELECT id FROM abs_notifications WHERE user_id=%s AND company_id=%s
                AND source_type='team_task' AND source_id=%s LIMIT 1""",
                (session["user_id"],company["id"],task["id"]))
            existing_task_alert = cur.fetchone()
            task_message = f"Task status: {task['status']}; due date: {task_due}."
            if existing_task_alert:
                cur.execute("""UPDATE abs_notifications SET title=%s,message=%s,priority='High',due_at=%s
                    WHERE id=%s AND user_id=%s AND company_id=%s""",
                    (task_title,task_message,datetime.combine(task_due,datetime.min.time()),
                     existing_task_alert["id"],session["user_id"],company["id"]))
            else:
                cur.execute("""INSERT INTO abs_notifications
                    (user_id,company_id,title,message,category,priority,source_type,source_id,due_at)
                    VALUES (%s,%s,%s,%s,'Team task','High','team_task',%s,%s)""",
                    (session["user_id"],company["id"],task_title,task_message,task["id"],
                     datetime.combine(task_due,datetime.min.time())))
        db.commit()
        cur.execute("""SELECT * FROM abs_notifications WHERE user_id=%s AND company_id=%s
            ORDER BY is_read ASC, COALESCE(due_at,created_at) ASC, created_at DESC""",
            (session["user_id"],company["id"]))
        notification_rows = cur.fetchall()
        unread_count = sum(1 for n in notification_rows if not n["is_read"])
        return _flask_render_template("index.html", active_view="notifications",
            company=company, notifications=notification_rows, unread_count=unread_count,
            user_name=session.get("user_name"), user_email=session.get("user_email"))
    finally:
        cur.close()
        db.close()


@app.route("/integrations", methods=["GET", "POST"])


# 24. INTEGRATIONS

def integrations():
    company, response = get_company_context_or_redirect()
    if response:
        return response
    db = get_db_connection()
    cur = db.cursor(dictionary=True)
    try:
        ensure_business_management_tables(cur)
        if request.method == "POST":
            action = request.form.get("action","save")
            if action == "delete":
                cur.execute("DELETE FROM abs_integrations WHERE id=%s AND user_id=%s AND company_id=%s",
                            (request.form.get("integration_id"),session["user_id"],company["id"]))
                db.commit()
                flash("Integration entry removed.", "success")
            else:
                name = request.form.get("integration_name","").strip()
                provider = request.form.get("provider","").strip()
                if name and provider:
                    cur.execute("""INSERT INTO abs_integrations
                        (user_id,company_id,integration_name,provider,description,connection_url,status)
                        VALUES (%s,%s,%s,%s,%s,%s,'Not connected')""",
                        (session["user_id"],company["id"],name,provider,
                         request.form.get("description","").strip() or None,
                         request.form.get("connection_url","").strip() or None))
                    db.commit()
                    flash("Integration details saved. Connect credentials through the provider's secure setup before enabling it.", "success")
                else:
                    flash("Enter an integration name and provider.", "error")
            return redirect(url_for("integrations"))
        cur.execute("SELECT * FROM abs_integrations WHERE user_id=%s AND company_id=%s ORDER BY created_at DESC",
                    (session["user_id"],company["id"]))
        integration_rows = cur.fetchall()
        return _flask_render_template("index.html", active_view="integrations",
            company=company, integrations=integration_rows, user_name=session.get("user_name"),
            user_email=session.get("user_email"))
    finally:
        cur.close()
        db.close()

#comming soon page for features that are not yet implemented
@app.route("/coming-soon/<feature>", methods=["GET", "POST"])
def coming_soon(feature):
    if "user_id" not in session:
        return redirect(url_for("login"))

    billing_views = {
        "subscription-plans": "subscription_plans",
        "billing-payments": "billing_payments",
        "billing-history": "billing_history",
        "usage-limits": "usage_limits",
    }
    if feature in billing_views:
        company, response = get_company_context_or_redirect()
        if response:
            return response
        db = get_db_connection()
        cur = db.cursor(dictionary=True)
        try:
            ensure_business_management_tables(cur)
            ensure_billing_tables(cur)

            if request.method == "POST":
                action = request.form.get("action", "").strip()
                if feature == "subscription-plans" and action == "request_plan":
                    plan_name = request.form.get("plan_name", "").strip()
                    billing_cycle = request.form.get("billing_cycle", "Monthly").strip()
                    allowed_plans = {"Starter", "Growth", "Professional"}
                    if plan_name not in allowed_plans or billing_cycle not in {"Monthly", "Annual"}:
                        flash("Choose a valid plan and billing cycle.", "error")
                    else:
                        cur.execute("""
                            INSERT INTO abs_subscriptions
                                (user_id, company_id, plan_name, billing_cycle, status)
                            VALUES (%s, %s, %s, %s, 'Plan requested')
                            ON DUPLICATE KEY UPDATE
                                plan_name=VALUES(plan_name),
                                billing_cycle=VALUES(billing_cycle),
                                status='Plan requested',
                                updated_at=CURRENT_TIMESTAMP
                        """, (session["user_id"], company["id"], plan_name, billing_cycle))
                        db.commit()
                        flash("Your plan request has been saved. No payment has been taken.", "success")
                    return redirect(url_for("coming_soon", feature=feature))

                if feature == "billing-payments" and action == "submit_payment":
                    try:
                        amount = float(request.form.get("amount", "0"))
                    except (TypeError, ValueError):
                        amount = 0
                    currency = request.form.get("currency", "ZAR").strip().upper()
                    method = request.form.get("payment_method", "").strip()
                    reference = request.form.get("payment_reference", "").strip()
                    notes = request.form.get("notes", "").strip() or None
                    if amount <= 0 or amount > 1000000000 or len(currency) > 8 or not method or not reference:
                        flash("Enter a valid amount, currency, payment method and reference.", "error")
                    else:
                        cur.execute("""
                            INSERT INTO abs_billing_payments
                                (user_id, company_id, amount, currency, payment_method,
                                 payment_reference, notes, status)
                            VALUES (%s, %s, %s, %s, %s, %s, %s, 'Pending Verification')
                        """, (session["user_id"], company["id"], amount, currency,
                              method, reference, notes))
                        db.commit()
                        flash("Payment details submitted for verification. Your payment is not marked as paid yet.", "success")
                    return redirect(url_for("coming_soon", feature=feature))

            cur.execute("""
                SELECT * FROM abs_subscriptions
                WHERE user_id=%s AND company_id=%s LIMIT 1
            """, (session["user_id"], company["id"]))
            subscription = cur.fetchone()

            context = {
                "company": company,
                "user_name": session.get("user_name"),
                "user_email": session.get("user_email"),
                "subscription": subscription,
                "active_view": billing_views[feature],
            }

            if feature == "billing-history":
                cur.execute("""
                    SELECT * FROM abs_billing_payments
                    WHERE user_id=%s AND company_id=%s
                    ORDER BY submitted_at DESC, id DESC
                """, (session["user_id"], company["id"]))
                context["billing_records"] = cur.fetchall()

            elif feature == "usage-limits":
                cur.execute("SELECT COUNT(*) AS n FROM customers WHERE user_id=%s", (session["user_id"],))
                customers_count = (cur.fetchone() or {}).get("n", 0)
                cur.execute("SELECT COUNT(*) AS n FROM invoices WHERE user_id=%s", (session["user_id"],))
                invoices_count = (cur.fetchone() or {}).get("n", 0)
                cur.execute("SELECT COUNT(*) AS n FROM abs_employees WHERE user_id=%s AND company_id=%s",
                            (session["user_id"], company["id"]))
                employees_count = (cur.fetchone() or {}).get("n", 0)
                cur.execute("SELECT COUNT(*) AS n FROM abs_documents WHERE user_id=%s AND company_id=%s",
                            (session["user_id"], company["id"]))
                documents_count = (cur.fetchone() or {}).get("n", 0)
                cur.execute("SELECT COUNT(*) AS n FROM abs_integrations WHERE user_id=%s AND company_id=%s",
                            (session["user_id"], company["id"]))
                integrations_count = (cur.fetchone() or {}).get("n", 0)
                cur.execute("SELECT COUNT(*) AS n FROM leads WHERE user_id=%s", (session["user_id"],))
                leads_count = (cur.fetchone() or {}).get("n", 0)
                context["usage"] = [
                    {"label": "Customers", "count": customers_count, "icon": "👥"},
                    {"label": "Invoices", "count": invoices_count, "icon": "🧾"},
                    {"label": "Team members", "count": employees_count, "icon": "🧑‍💼"},
                    {"label": "Documents", "count": documents_count, "icon": "📄"},
                    {"label": "Integrations", "count": integrations_count, "icon": "🔗"},
                    {"label": "Leads", "count": leads_count, "icon": "🎯"},
                ]

            return _flask_render_template("index.html", **context)
        finally:
            cur.close()
            db.close()

    functional_routes = {
        "employees-team": "employees_team",
        "documents-reports": "documents_reports",
        "notifications": "notifications",
        "integrations": "integrations",
    }
    if feature in functional_routes:
        return redirect(url_for(functional_routes[feature]))

    features = {
        "facebook-analytics": {"title": "Facebook Analytics", "icon": "📘", "category": "BUSINESS INTELLIGENCE", "description": "Connect Facebook Page insights and review audience engagement, reach, and lead activity.", "status": "Under Construction"},
        "whatsapp-analytics": {"title": "WhatsApp Analytics", "icon": "💬", "category": "BUSINESS INTELLIGENCE", "description": "WhatsApp business messaging analytics and conversation insights are being prepared.", "status": "Under Construction"},
        "altair-ai-assistant": {"title": "Altair AI Assistant", "icon": "✨", "category": "BUSINESS INTELLIGENCE", "description": "Use Otis from the dashboard to ask questions about your business.", "status": "Available"},
    }
    feature_data = features.get(feature)
    if not feature_data:
        abort(404)
    company, response = get_company_context_or_redirect()
    if response:
        return response
    return _flask_render_template(
        "index.html", active_view="coming_soon", company=company,
        feature=feature_data, feature_slug=feature,
        user_name=session.get("user_name"), user_email=session.get("user_email")
    )

@app.route("/forecasting", methods=["GET", "POST"])


# 25. FORECASTING PAGE

def forecasting():
    """Build a transparent planning forecast from this company's recorded invoices and expenses."""
    if "user_id" not in session:
        return redirect(url_for("login"))
    company, response = get_company_context_or_redirect()
    if response:
        return response

    try:
        period = int(request.values.get("period", 3))
    except (TypeError, ValueError):
        period = 3
    if period not in (3, 6, 12):
        period = 3
    try:
        revenue_change = float(request.values.get("revenue_change", 0))
        expense_change = float(request.values.get("expense_change", 0))
    except (TypeError, ValueError):
        revenue_change, expense_change = 0.0, 0.0
    revenue_change = max(-50.0, min(100.0, revenue_change))
    expense_change = max(-50.0, min(100.0, expense_change))

    db = get_db_connection()
    cur = db.cursor(dictionary=True)
    try:
        cur.execute("""
            SELECT invoice_date, created_at, amount, status
            FROM invoices WHERE user_id=%s
        """, (session["user_id"],))
        invoice_rows = cur.fetchall()

        cur.execute("""
            SELECT expense_date, amount
            FROM expenses WHERE user_id=%s
        """, (session["user_id"],))
        expense_rows = cur.fetchall()

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM invoices WHERE user_id=%s
              AND LOWER(COALESCE(status,'')) IN ('pending','unpaid','sent','draft','overdue','late')
        """, (session["user_id"],))
        outstanding = float((cur.fetchone() or {}).get("total") or 0)

        cur.execute("""
            SELECT COALESCE(SUM(amount), 0) AS total
            FROM invoices WHERE user_id=%s
              AND LOWER(COALESCE(status,'')) IN ('overdue','late')
        """, (session["user_id"],))
        overdue = float((cur.fetchone() or {}).get("total") or 0)
    finally:
        cur.close()
        db.close()

    today = date.today()
    history_months = []
    for offset in range(11, -1, -1):
        y, m = today.year, today.month - offset
        while m <= 0:
            y -= 1
            m += 12
        history_months.append(date(y, m, 1))

    def as_day(value):
        if not value:
            return None
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        try:
            return datetime.fromisoformat(str(value)[:10]).date()
        except (TypeError, ValueError):
            return None

    revenue_map = {d.strftime("%Y-%m"): 0.0 for d in history_months}
    expense_map = {d.strftime("%Y-%m"): 0.0 for d in history_months}
    paid_statuses = {"paid", "complete", "completed"}

    for row in invoice_rows:
        day = as_day(row.get("invoice_date") or row.get("created_at"))
        status = str(row.get("status") or "").strip().lower()
        if day and day.strftime("%Y-%m") in revenue_map and status in paid_statuses:
            revenue_map[day.strftime("%Y-%m")] += float(row.get("amount") or 0)

    for row in expense_rows:
        day = as_day(row.get("expense_date"))
        if day and day.strftime("%Y-%m") in expense_map:
            expense_map[day.strftime("%Y-%m")] += float(row.get("amount") or 0)

    revenue_history = [round(revenue_map[d.strftime("%Y-%m")], 2) for d in history_months]
    expense_history = [round(expense_map[d.strftime("%Y-%m")], 2) for d in history_months]
    data_months = sum(1 for i in range(12) if revenue_history[i] or expense_history[i])

    def forecast_series(values, steps):
        """Linear trend when enough observations exist; otherwise use a cautious mean baseline."""
        nonzero = [v for v in values if v > 0]
        if not nonzero:
            return [0.0] * steps, "No recorded history"
        if len(nonzero) >= 3:
            model = LinearRegression()
            x = np.arange(len(values)).reshape(-1, 1)
            model.fit(x, np.asarray(values, dtype=float))
            future_x = np.arange(len(values), len(values) + steps).reshape(-1, 1)
            preds = model.predict(future_x)
            method = "Linear trend across the last 12 calendar months"
        else:
            baseline = float(np.mean(nonzero))
            preds = np.repeat(baseline, steps)
            method = "Average of months with recorded activity (limited history)"
        return [round(max(0.0, float(v)), 2) for v in preds], method

    revenue_base, revenue_method = forecast_series(revenue_history, period)
    expense_base, expense_method = forecast_series(expense_history, period)
    revenue_forecast = [round(v * (1 + revenue_change / 100), 2) for v in revenue_base]
    expense_forecast = [round(v * (1 + expense_change / 100), 2) for v in expense_base]

    forecast_revenue_total = round(sum(revenue_forecast), 2)
    forecast_expense_total = round(sum(expense_forecast), 2)
    forecast_net_total = round(forecast_revenue_total - forecast_expense_total, 2)

    future_months = []
    y, m = today.year, today.month
    for _ in range(period):
        m += 1
        if m > 12:
            m = 1
            y += 1
        future_months.append(date(y, m, 1))
    chart_labels = [d.strftime("%b %y") for d in history_months + future_months]
    revenue_chart = revenue_history + [None] * period
    expense_chart = expense_history + [None] * period
    forecast_revenue_chart = [None] * 12 + revenue_forecast
    forecast_expense_chart = [None] * 12 + expense_forecast

    insights = []
    if data_months == 0:
        insights.append("There is not enough recorded financial activity yet. Add paid invoices and expenses to establish a useful baseline.")
    elif data_months < 4:
        insights.append("Only a small number of the last 12 months contain financial activity. Treat this estimate as an early planning guide.")
    else:
        insights.append(f"The model found recorded activity in {data_months} of the last 12 calendar months.")
    if forecast_net_total < 0:
        insights.append("The selected scenario projects expenses above paid-invoice revenue. Review costs and consider ways to improve collections.")
    else:
        insights.append("The selected scenario projects paid-invoice revenue above recorded expenses. Keep monitoring actual results against the estimate.")
    if outstanding > 0:
        insights.append(f"Outstanding invoices total {outstanding:,.2f}. This is not included as received revenue in the forecast.")
    if revenue_change or expense_change:
        insights.append(f"What-if scenario applied: revenue {revenue_change:+.0f}% and expenses {expense_change:+.0f}% versus the baseline.")

    data_quality = "No history yet" if data_months == 0 else ("Limited history" if data_months < 4 else "Based on recorded data")
    data_note = "Only records saved in this Altair account are included. Missing or incorrectly dated records can affect the estimate."
    total_paid = round(sum(revenue_history), 2)
    total_expenses = round(sum(expense_history), 2)

    return _flask_render_template(
        "index.html", active_view="forecasting", company=company,
        user_name=session.get("user_name"), user_email=session.get("user_email"),
        period=period, revenue_change=revenue_change, expense_change=expense_change,
        forecast_revenue_total=forecast_revenue_total,
        forecast_expense_total=forecast_expense_total,
        forecast_net_total=forecast_net_total, outstanding=outstanding, overdue=overdue,
        chart_labels=chart_labels, revenue_chart=revenue_chart,
        expense_chart=expense_chart, forecast_revenue_chart=forecast_revenue_chart,
        forecast_expense_chart=forecast_expense_chart, insights=insights,
        data_quality=data_quality, data_note=data_note,
        total_paid=total_paid, total_expenses=total_expenses,
        data_months=data_months, revenue_method=revenue_method,
        expense_method=expense_method,
    )









@app.route("/customers", endpoint="customers")


# 26. CUSTOMER MANAGEMENT — CUSTOMER LIST AND COMPATIBILITY ROUTE

def customers_compatibility():
    return redirect(url_for("customer"))










@app.route("/customer")


# 27. CUSTOMER MANAGEMENT — CUSTOMER LIST

def customer():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    try:

        

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

        if company is None:

            return redirect(
                url_for("company_setup")
            )

        

        cursor.execute(
            """
            SELECT *
            FROM customers
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (user_id,)
        )

        customers = cursor.fetchall()

        

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM customers
            WHERE user_id = %s
            """,
            (user_id,)
        )

        total_customers = cursor.fetchone()["total"]

        

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM customers
            WHERE user_id = %s
            AND MONTH(created_at) = MONTH(CURRENT_DATE())
            AND YEAR(created_at) = YEAR(CURRENT_DATE())
            """,
            (user_id,)
        )

        new_customers = cursor.fetchone()["total"]

        

        cursor.execute(
            """
            SELECT COUNT(*) AS total
            FROM customers
            WHERE user_id = %s
            AND status = 'Active'
            """,
            (user_id,)
        )

        active_customers = cursor.fetchone()["total"]

        

        cursor.execute(
            """
            SELECT COALESCE(
                AVG(total_spent),
                0
            ) AS average_value
            FROM customers
            WHERE user_id = %s
            """,
            (user_id,)
        )

        average_value = cursor.fetchone()[
            "average_value"
        ]

        return render_template(
            "customer.html",

            company=company,

            customers=customers,

            total_customers=total_customers,

            new_customers=new_customers,

            active_customers=active_customers,

            average_value=average_value,

            user_name=session.get(
                "user_name"
            ),

            user_email=session.get(
                "user_email"
            )
        )

    finally:

        cursor.close()
        db.close()











@app.route(
    "/customer/add",
    methods=["POST"]
)


# 28. CUSTOMER MANAGEMENT — ADD CUSTOMER

def add_customer():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    name = request.form.get(
        "name",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    company_name = request.form.get(
        "company_name",
        ""
    ).strip()

    address = request.form.get(
        "address",
        ""
    ).strip()

    city = request.form.get(
        "city",
        ""
    ).strip()

    country = request.form.get(
        "country",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Active"
    ).strip()

    notes = request.form.get(
        "notes",
        ""
    ).strip()

    if not name:

        flash(
            "Customer name is required.",
            "error"
        )

        return redirect(
            url_for("customer")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO customers
            (
                user_id,
                name,
                email,
                phone,
                company_name,
                address,
                city,
                country,
                status,
                notes
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                user_id,
                name,
                email,
                phone,
                company_name,
                address,
                city,
                country,
                status,
                notes
            )
        )

        db.commit()

        flash(
            "Customer added successfully!",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "ERROR ADDING CUSTOMER:",
            e
        )

        flash(
            "Could not add customer.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("customer")
    )


@app.route("/customer/<int:customer_id>/history")


# 29. CUSTOMER MANAGEMENT — CUSTOMER HISTORY

def customer_history(customer_id):

    
    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please log in first."
        }), 401

    user_id = session["user_id"]

    db = None
    cursor = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute("""
            SELECT
                id,
                name,
                email,
                phone,
                company_name,
                total_spent
            FROM customers
            WHERE id = %s
              AND user_id = %s
            LIMIT 1
        """, (customer_id, user_id))

        customer_record = cursor.fetchone()

        if not customer_record:
            return jsonify({
                "success": False,
                "message": "Customer not found."
            }), 404

        
        
        

        customer_email = (
            customer_record.get("email") or ""
        ).strip()

        customer_name = (
            customer_record.get("name") or ""
        ).strip()

        if customer_email:

            cursor.execute("""
                SELECT
                    id,
                    invoice_number,
                    customer_name,
                    customer_email,
                    item_name,
                    invoice_date,
                    due_date,
                    amount,
                    status
                FROM invoices
                WHERE user_id = %s
                  AND LOWER(TRIM(customer_email)) = LOWER(%s)
                ORDER BY invoice_date DESC, id DESC
            """, (
                user_id,
                customer_email
            ))

        else:

            cursor.execute("""
                SELECT
                    id,
                    invoice_number,
                    customer_name,
                    customer_email,
                    item_name,
                    invoice_date,
                    due_date,
                    amount,
                    status
                FROM invoices
                WHERE user_id = %s
                  AND LOWER(TRIM(customer_name)) = LOWER(%s)
                ORDER BY invoice_date DESC, id DESC
            """, (
                user_id,
                customer_name
            ))

        invoices = cursor.fetchall()

        
        
        

        total_invoiced = 0.0
        total_paid = 0.0
        outstanding_balance = 0.0
        overdue_balance = 0.0

        for invoice in invoices:

            amount = float(invoice.get("amount") or 0)

            status = (
                invoice.get("status") or ""
            ).strip().lower()

            total_invoiced += amount

            if status == "paid":

                total_paid += amount

            else:

                outstanding_balance += amount

                if status == "overdue":
                    overdue_balance += amount

            
            for date_field in ("invoice_date", "due_date"):

                date_value = invoice.get(date_field)

                if date_value is not None:
                    invoice[date_field] = str(date_value)

            
            invoice["amount"] = amount

        
        
        

        return jsonify({
            "success": True,

            "customer": {
                "id": customer_record["id"],
                "name": customer_record["name"],
                "email": customer_record.get("email"),
                "phone": customer_record.get("phone"),
                "company_name": customer_record.get("company_name")
            },

            "financial_summary": {
                "total_invoiced": round(total_invoiced, 2),
                "total_paid": round(total_paid, 2),
                "outstanding_balance": round(
                    outstanding_balance, 2
                ),
                "overdue_balance": round(overdue_balance, 2),
                "invoice_count": len(invoices)
            },

            "invoices": invoices
        })

    except Exception as e:

        app.logger.exception(
            "CUSTOMER FINANCIAL HISTORY ERROR"
        )

        return jsonify({
            "success": False,
            "message": "Could not load customer financial history."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()



@app.route(
    "/customer/<int:customer_id>/edit",
    methods=["POST"]
)


# 30. CUSTOMER MANAGEMENT — EDIT CUSTOMER

def edit_customer(customer_id):

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please log in first."
        }), 401

    user_id = session["user_id"]

    
    name = request.form.get("name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    company_name = request.form.get(
        "company_name", ""
    ).strip()

    address = request.form.get("address", "").strip()
    city = request.form.get("city", "").strip()
    country = request.form.get("country", "").strip()
    status = request.form.get("status", "Active").strip()
    notes = request.form.get("notes", "").strip()

    
    if not name:
        return jsonify({
            "success": False,
            "message": "Customer name is required."
        }), 400

    if status not in ("Active", "Inactive"):
        return jsonify({
            "success": False,
            "message": "Invalid customer status."
        }), 400

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            UPDATE customers
            SET
                name = %s,
                email = %s,
                phone = %s,
                company_name = %s,
                address = %s,
                city = %s,
                country = %s,
                status = %s,
                notes = %s
            WHERE id = %s
              AND user_id = %s
        """, (
            name,
            email,
            phone,
            company_name,
            address,
            city,
            country,
            status,
            notes,
            customer_id,
            user_id
        ))

        if cursor.rowcount == 0:

            
            
            cursor.execute("""
                SELECT id
                FROM customers
                WHERE id = %s
                  AND user_id = %s
                LIMIT 1
            """, (customer_id, user_id))

            if not cursor.fetchone():
                db.rollback()

                return jsonify({
                    "success": False,
                    "message": "Customer not found."
                }), 404

        db.commit()

        return jsonify({
            "success": True,
            "message": "Customer updated successfully."
        })

    except Exception:

        if db:
            db.rollback()

        app.logger.exception("CUSTOMER UPDATE ERROR")

        return jsonify({
            "success": False,
            "message": "Could not update customer."
        }), 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()












@app.route(
    "/customer/<int:customer_id>/delete",
    methods=["POST"]
)


# 31. CUSTOMER MANAGEMENT — DELETE CUSTOMER

def delete_customer(customer_id):

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please log in first."
        }), 401

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            DELETE FROM customers
            WHERE id = %s
              AND user_id = %s
        """, (
            customer_id,
            user_id
        ))

        if cursor.rowcount == 0:

            db.rollback()

            return jsonify({
                "success": False,
                "message": "Customer not found."
            }), 404

        db.commit()

        return jsonify({
            "success": True,
            "message": "Customer deleted successfully."
        })

    except Exception:

        if db:
            db.rollback()

        app.logger.exception("CUSTOMER DELETE ERROR")

        return jsonify({
            "success": False,
            "message": (
                "Could not delete customer. "
                "Check whether another table requires this customer record."
            )
        }), 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()                        

@app.route("/invoice")


# 32. INVOICE PART — INVOICE LIST AND SUMMARY

def invoice():

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

        
        
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quotations (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                user_id BIGINT NOT NULL,
                quotation_number VARCHAR(50) NOT NULL,
                customer_name VARCHAR(255) NOT NULL,
                customer_email VARCHAR(254) NULL,
                customer_phone VARCHAR(50) NULL,
                description TEXT NOT NULL,
                quantity DECIMAL(12, 2) NOT NULL DEFAULT 1.00,
                unit_price DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                discount_percent DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
                tax_percent DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
                subtotal DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                discount_amount DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                tax_amount DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                total DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                quotation_date DATE NOT NULL,
                valid_until DATE NULL,
                terms TEXT NULL,
                notes TEXT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Draft',
                converted_invoice_id BIGINT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_quotation_user_number (user_id, quotation_number),
                INDEX idx_quotations_user_status (user_id, status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )

        
        cursor.execute(
            """
            SELECT *
            FROM quotations
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (user_id,)
        )
        quotations = cursor.fetchall()

        
        

        cursor.execute(
            """
            SELECT *
            FROM invoices
            WHERE user_id = %s
            ORDER BY id DESC
            """,
            (user_id,)
        )

        invoices = cursor.fetchall()

        
        
        

        cursor.execute(
            """
            SELECT

                COUNT(*) AS total_invoices,

                COALESCE(
                    SUM(amount),
                    0
                ) AS total_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Paid'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS paid_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Pending'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS pending_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Overdue'
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS overdue_amount,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Paid'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS paid_invoices,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Pending'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS pending_invoices,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status = 'Overdue'
                            THEN 1
                            ELSE 0
                        END
                    ),
                    0
                ) AS overdue_invoices

            FROM invoices
            WHERE user_id = %s
            """,
            (user_id,)
        )

        stats = cursor.fetchone()

        
        
        

        return render_template(
            "invoice.html",

            company=company,

            invoices=invoices,

            quotations=quotations,

            total_invoices=stats["total_invoices"] or 0,

            total_amount=stats["total_amount"] or 0,

            paid_amount=stats["paid_amount"] or 0,

            pending_amount=stats["pending_amount"] or 0,

            overdue_amount=stats["overdue_amount"] or 0,

            paid_invoices=stats["paid_invoices"] or 0,

            pending_invoices=stats["pending_invoices"] or 0,

            overdue_invoices=stats["overdue_invoices"] or 0,

            user_name=session.get("user_name"),

            user_email=session.get("user_email")
        )

    except Exception as e:

        print("INVOICE PAGE ERROR:", e)

        flash(
            "Could not load the invoice page. Please try again.",
            "error"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

@app.route(
    "/invoice/create",
    methods=["POST"]
)


# 33. INVOICE PART — CREATE / SAVE INVOICE

def create_invoice():

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    
    
    

    customer_name = request.form.get(
        "customer_name",
        ""
    ).strip()

    customer_email = request.form.get(
        "customer_email",
        ""
    ).strip()

    item_name = request.form.get(
        "item_name",
        ""
    ).strip()

    
    

    if not item_name:

        item_name = request.form.get(
            "description",
            ""
        ).strip()

    amount = request.form.get(
        "amount",
        ""
    ).strip()

    due_date = request.form.get(
        "due_date",
        ""
    ).strip()

    notes = request.form.get(
        "notes",
        ""
    ).strip()

    
    
    

    if not customer_name:

        flash(
            "Customer name is required.",
            "error"
        )

        return redirect(url_for("invoice"))

    
    
    

    if not item_name:

        flash(
            "Invoice item or description is required.",
            "error"
        )

        return redirect(url_for("invoice"))

    
    
    

    try:

        amount_value = float(amount)

        if amount_value <= 0:
            raise ValueError

    except (ValueError, TypeError):

        flash(
            "Please enter a valid amount greater than zero.",
            "error"
        )

        return redirect(url_for("invoice"))

    
    
    

    if due_date:

        try:

            due_date = date.fromisoformat(due_date)

        except ValueError:

            flash(
                "Please enter a valid invoice due date.",
                "error"
            )

            return redirect(url_for("invoice"))

    else:

        due_date = None

    
    
    

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        
        
              
        cursor.execute(
            """
            SELECT invoice_number
            FROM invoices
            WHERE user_id = %s
            """,
            (user_id,)
        )

        invoice_rows = cursor.fetchall()

        highest_number = 1000

        for row in invoice_rows:

            current_invoice = row[0]

            if not current_invoice:
                continue

            try:

                if current_invoice.startswith("INV-"):

                    current_number = int(
                        current_invoice[4:]
                    )

                    if current_number > highest_number:

                        highest_number = current_number

            except (ValueError, TypeError):

                continue

        invoice_number = f"INV-{highest_number + 1}"

        
        
        

        invoice_date = date.today()

        
        
        

        cursor.execute(
            """
            INSERT INTO invoices
            (
                user_id,
                invoice_number,
                customer_name,
                customer_email,
                item_name,
                invoice_date,
                due_date,
                amount,
                status,
                notes
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'Pending',
                %s
            )
            """,
            (
                user_id,
                invoice_number,
                customer_name,
                customer_email,
                item_name,
                invoice_date,
                due_date,
                amount_value,
                notes
            )
        )

        db.commit()

        flash(
            f"Invoice {invoice_number} created successfully!",
            "success"
        )

    except mysql.connector.IntegrityError as e:

        if db:
            db.rollback()

        print(
            "CREATE INVOICE INTEGRITY ERROR:",
            e
        )

        flash(
            "An invoice number conflict occurred. Please try again.",
            "error"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "CREATE INVOICE ERROR:",
            e
        )

        flash(
            "Could not create the invoice. Please try again.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(url_for("invoice"))

@app.route("/quotations/create", methods=["POST"])


# 34. QUOTATION PART — CREATE QUOTATION

def create_quotation():
    """Create a quotation for the authenticated user's own account."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    customer_name = request.form.get("customer_name", "").strip()
    customer_email = request.form.get("customer_email", "").strip()
    customer_phone = request.form.get("customer_phone", "").strip()
    description = (
        request.form.get("description", "").strip()
        or request.form.get("item_name", "").strip()
    )
    terms = request.form.get("terms", "").strip()
    notes = request.form.get("notes", "").strip()
    quotation_date_raw = request.form.get("quotation_date", "").strip()
    valid_until_raw = request.form.get("valid_until", "").strip()

    def read_decimal(field, default="0"):
        raw = request.form.get(field, default).strip()
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError
        return value

    if not customer_name:
        flash("Customer name is required to create a quotation.", "error")
        return redirect(url_for("invoice"))

    if not description:
        flash("Please enter the quotation description.", "error")
        return redirect(url_for("invoice"))

    if len(customer_name) > 255 or len(customer_email) > 254 or len(customer_phone) > 50:
        flash("One of the customer fields is too long.", "error")
        return redirect(url_for("invoice"))

    try:
        quantity = read_decimal("quantity", "1")
        unit_price = read_decimal("unit_price", "0")
        discount_percent = read_decimal("discount_percent", "0")
        tax_percent = read_decimal("tax_percent", "0")

        if quantity <= 0 or unit_price < 0:
            raise ValueError
        if not 0 <= discount_percent <= 100 or not 0 <= tax_percent <= 100:
            raise ValueError

        q_date = date.fromisoformat(quotation_date_raw) if quotation_date_raw else date.today()
        valid_until = date.fromisoformat(valid_until_raw) if valid_until_raw else None
        if valid_until and valid_until < q_date:
            raise ValueError
    except (ValueError, TypeError, OverflowError):
        flash("Check quantity, price, discount, tax and quotation dates.", "error")
        return redirect(url_for("invoice"))

    subtotal = round(quantity * unit_price, 2)
    discount_amount = round(subtotal * discount_percent / 100, 2)
    taxable_amount = max(0, subtotal - discount_amount)
    tax_amount = round(taxable_amount * tax_percent / 100, 2)
    total = round(taxable_amount + tax_amount, 2)

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()

        
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS quotations (
                id BIGINT AUTO_INCREMENT PRIMARY KEY,
                user_id BIGINT NOT NULL,
                quotation_number VARCHAR(50) NOT NULL,
                customer_name VARCHAR(255) NOT NULL,
                customer_email VARCHAR(254) NULL,
                customer_phone VARCHAR(50) NULL,
                description TEXT NOT NULL,
                quantity DECIMAL(12, 2) NOT NULL DEFAULT 1.00,
                unit_price DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                discount_percent DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
                tax_percent DECIMAL(5, 2) NOT NULL DEFAULT 0.00,
                subtotal DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                discount_amount DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                tax_amount DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                total DECIMAL(14, 2) NOT NULL DEFAULT 0.00,
                quotation_date DATE NOT NULL,
                valid_until DATE NULL,
                terms TEXT NULL,
                notes TEXT NULL,
                status VARCHAR(30) NOT NULL DEFAULT 'Draft',
                converted_invoice_id BIGINT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                UNIQUE KEY uq_quotation_user_number (user_id, quotation_number),
                INDEX idx_quotations_user_status (user_id, status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
            """
        )

        
        cursor.execute(
            "SELECT quotation_number FROM quotations WHERE user_id = %s",
            (user_id,)
        )
        rows = cursor.fetchall()
        highest_number = 1000
        for row in rows:
            value = row[0]
            if value and value.startswith("QUO-"):
                try:
                    highest_number = max(highest_number, int(value[4:]))
                except (ValueError, TypeError):
                    pass
        quotation_number = f"QUO-{highest_number + 1}"

        cursor.execute(
            """
            INSERT INTO quotations (
                user_id, quotation_number, customer_name, customer_email,
                customer_phone, description, quantity, unit_price,
                discount_percent, tax_percent, subtotal, discount_amount,
                tax_amount, total, quotation_date, valid_until, terms, notes, status
            )
            VALUES (
                %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, 'Draft'
            )
            """,
            (
                user_id, quotation_number, customer_name,
                customer_email or None, customer_phone or None, description,
                quantity, unit_price, discount_percent, tax_percent, subtotal,
                discount_amount, tax_amount, total, q_date, valid_until,
                terms or None, notes or None
            )
        )
        quotation_id = cursor.lastrowid
        db.commit()
        flash(f"Quotation {quotation_number} created successfully.", "success")
        return redirect(url_for("view_quotation", quotation_id=quotation_id))

    except mysql.connector.IntegrityError:
        if db:
            db.rollback()
        app.logger.exception("CREATE QUOTATION INTEGRITY ERROR")
        flash("A quotation number conflict occurred. Please try again.", "error")
    except Exception:
        if db:
            db.rollback()
        app.logger.exception("CREATE QUOTATION ERROR")
        flash("Could not create the quotation. Please try again.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    return redirect(url_for("invoice"))










# 35. QUOTATION PART — SHARING, PUBLIC VIEW AND DOWNLOAD

def quotation_share_token(quotation_id):
    serializer = URLSafeSerializer(app.secret_key, salt="altair-public-quotation-v1")
    return serializer.dumps({"quotation_id": int(quotation_id)})


app.jinja_env.globals["quotation_share_token"] = quotation_share_token


@app.route("/shared/quotations/<int:quotation_id>/<token>", methods=["GET"])
def public_view_quotation(quotation_id, token):
    try:
        payload = URLSafeSerializer(app.secret_key, salt="altair-public-quotation-v1").loads(token)
        if int(payload.get("quotation_id", -1)) != int(quotation_id):
            abort(404)
    except (BadSignature, TypeError, ValueError, AttributeError):
        abort(404)

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM quotations WHERE id=%s LIMIT 1", (quotation_id,))
        quotation = cursor.fetchone()
        if not quotation:
            abort(404)
        cursor.execute("SELECT * FROM companies WHERE user_id=%s LIMIT 1", (quotation["user_id"],))
        company = cursor.fetchone()
        return render_template("view_quotation.html", company=company, quotation=quotation,
                               user_name="Customer", public_document=True)
    except Exception as exc:
        if getattr(exc, "code", None) == 404:
            raise
        app.logger.exception("PUBLIC QUOTATION VIEW ERROR: %s", exc)
        return "Could not load this quotation. Please try again later.", 500
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()



@app.route("/quotations/<int:quotation_id>/download", methods=["GET"])
def download_quotation(quotation_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("SELECT id FROM quotations WHERE id=%s AND user_id=%s LIMIT 1",
                       (quotation_id, session["user_id"]))
        if not cursor.fetchone():
            return "Quotation not found.", 404
        return redirect(url_for("view_quotation", quotation_id=quotation_id))
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()



@app.route("/quotations/<int:quotation_id>", methods=["GET"])


# 36. QUOTATION PART — VIEW AND UPDATE QUOTATION

def view_quotation(quotation_id):
    """Display one quotation belonging to the currently authenticated user."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM companies WHERE user_id = %s LIMIT 1",
            (session["user_id"],)
        )
        company = cursor.fetchone()

        cursor.execute(
            "SELECT * FROM quotations WHERE id = %s AND user_id = %s LIMIT 1",
            (quotation_id, session["user_id"])
        )
        quotation = cursor.fetchone()

        if not quotation:
            flash("Quotation not found in your account.", "error")
            return redirect(url_for("invoice"))

        return render_template(
            "view_quotation.html",
            company=company,
            quotation=quotation,
            user_name=session.get("user_name", "User")
        )
    except Exception:
        app.logger.exception("VIEW QUOTATION ERROR")
        flash("Could not open this quotation. Please try again.", "error")
        return redirect(url_for("invoice"))
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()







@app.route("/quotations/<int:quotation_id>/status", methods=["POST"])
def update_quotation_status(quotation_id):
    """Update status only when the quotation belongs to the logged-in user."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    allowed_statuses = {"Draft", "Sent", "Accepted", "Rejected", "Expired"}
    status = request.form.get("status", "").strip()
    if status not in allowed_statuses:
        flash("Please select a valid quotation status.", "error")
        return redirect(url_for("invoice"))

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute(
            """
            UPDATE quotations
            SET status = %s
            WHERE id = %s AND user_id = %s
            """,
            (status, quotation_id, session["user_id"])
        )
        if cursor.rowcount == 0:
            db.rollback()
            flash("Quotation not found in your account.", "error")
        else:
            db.commit()
            flash("Quotation status updated.", "success")
    except Exception:
        if db:
            db.rollback()
        app.logger.exception("UPDATE QUOTATION STATUS ERROR")
        flash("Could not update quotation status.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    return redirect(url_for("invoice"))


@app.route(
    "/invoice/view/<int:invoice_id>",
    methods=["GET"]
)


# 37. INVOICE PART — VIEW INVOICE DETAILS

def view_invoice(invoice_id):

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

        
        
              

        cursor.execute(
            """
            SELECT *
            FROM invoices
            WHERE id = %s
            AND user_id = %s
            LIMIT 1
            """,
            (
                invoice_id,
                user_id
            )
        )

        invoice_data = cursor.fetchone()

        
        
        

        if not invoice_data:

            return "Invoice not found.", 404

        
        
        

        return render_template(
            "invoice_view.html",

            invoice=invoice_data,

            company=company,

            user_name=session.get("user_name"),

            user_email=session.get("user_email")
        )

    except Exception as e:

        print(
            "VIEW INVOICE ERROR:",
            e
        )

        return "Could not load the invoice.", 500

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()




@app.route("/invoice/<int:invoice_id>/download", methods=["GET"])


# 38. INVOICE PART — DOWNLOAD INVOICE

def download_invoice(invoice_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()
        cursor.execute("SELECT id FROM invoices WHERE id=%s AND user_id=%s LIMIT 1",
                       (invoice_id, session["user_id"]))
        if not cursor.fetchone():
            return "Invoice not found.", 404
        return redirect(url_for("view_invoice", invoice_id=invoice_id))
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()










@app.route(
    "/invoice/<int:invoice_id>/paid",
    methods=["POST"]
)


# 39. INVOICE PART — MARK INVOICE AS PAID

def mark_invoice_paid(invoice_id):

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        
        
        

        cursor.execute(
            """
            UPDATE invoices
            SET status = 'Paid'
            WHERE id = %s
            AND user_id = %s
            """,
            (
                invoice_id,
                user_id
            )
        )

        db.commit()

        if cursor.rowcount > 0:

            flash(
                "Invoice marked as paid.",
                "success"
            )

        else:

            flash(
                "Invoice not found or already marked as paid.",
                "error"
            )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "MARK INVOICE PAID ERROR:",
            e
        )

        flash(
            "Could not update the invoice.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(url_for("invoice"))









@app.route(
    "/invoice/<int:invoice_id>/delete",
    methods=["POST"]
)


# 40. INVOICE PART — DELETE INVOICE

def delete_invoice(invoice_id):

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        
        
        

        cursor.execute(
            """
            DELETE FROM invoices
            WHERE id = %s
            AND user_id = %s
            """,
            (
                invoice_id,
                user_id
            )
        )

        db.commit()

        if cursor.rowcount > 0:

            flash(
                "Invoice deleted successfully.",
                "success"
            )

        else:

            flash(
                "Invoice not found.",
                "error"
            )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE INVOICE ERROR:",
            e
        )

        flash(
            "Could not delete the invoice.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(url_for("invoice"))


@app.route(
    "/invoice/<int:invoice_id>/remind",
    methods=["POST"]
)


# 41. INVOICE PART — SEND PAYMENT REMINDER

def remind_invoice(invoice_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    try:

        cursor.execute(
            """
            SELECT
                customer_name,
                customer_email,
                invoice_number

            FROM invoices

            WHERE id = %s
            AND user_id = %s

            LIMIT 1
            """,
            (
                invoice_id,
                user_id
            )
        )

        invoice_data = cursor.fetchone()

        if not invoice_data:

            flash(
                "Invoice not found.",
                "error"
            )

            return redirect(
                url_for("invoice")
            )

        flash(
            f"Reminder prepared for {invoice_data['customer_name']}.",
            "success"
        )

        return redirect(
            url_for("invoice")
        )

    finally:

        cursor.close()
        db.close()




# ==========================================
# WHATSAPP ANALYTICS - DATABASE AND WEBHOOK
# ==========================================

def ensure_whatsapp_tables(cur):

    cur.execute("""
        CREATE TABLE IF NOT EXISTS abs_whatsapp_accounts (
            id BIGINT NOT NULL AUTO_INCREMENT,
            user_id BIGINT NOT NULL,
            company_id BIGINT NOT NULL,
            waba_id VARCHAR(100) NOT NULL,
            phone_number_id VARCHAR(100) NOT NULL,
            display_phone_number VARCHAR(50),
            business_name VARCHAR(255),
            access_token MEDIUMTEXT,
            connection_status VARCHAR(40) DEFAULT 'connected',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                ON UPDATE CURRENT_TIMESTAMP,

            PRIMARY KEY (id),
            UNIQUE KEY uq_whatsapp_phone (phone_number_id),
            INDEX idx_whatsapp_company (user_id, company_id),
            INDEX idx_whatsapp_waba (waba_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS abs_whatsapp_events (
            id BIGINT NOT NULL AUTO_INCREMENT,
            company_id BIGINT NOT NULL,
            user_id BIGINT NOT NULL,
            waba_id VARCHAR(100),
            phone_number_id VARCHAR(100),
            message_id VARCHAR(255),
            event_hash CHAR(64) NOT NULL,
            direction VARCHAR(20),
            message_type VARCHAR(40),
            message_status VARCHAR(40),
            event_timestamp BIGINT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

            PRIMARY KEY (id),
            UNIQUE KEY uq_whatsapp_event_hash (event_hash),
            INDEX idx_whatsapp_events_company (company_id),
            INDEX idx_whatsapp_events_time (company_id, event_timestamp),
            INDEX idx_whatsapp_events_message (message_id)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)


@app.route("/whatsapp/webhook", methods=["GET", "POST"])
def whatsapp_webhook():

    # --------------------------------------
    # META WEBHOOK VERIFICATION
    # --------------------------------------

    if request.method == "GET":

        mode = request.args.get("hub.mode")
        token = request.args.get("hub.verify_token", "")
        challenge = request.args.get("hub.challenge", "")

        verify_token = os.environ.get(
            "WHATSAPP_VERIFY_TOKEN", ""
        ).strip()

        if (
            mode == "subscribe"
            and verify_token
            and hmac.compare_digest(token, verify_token)
        ):
            return challenge, 200, {"Content-Type": "text/plain; charset=utf-8"}

        return "Verification failed", 403

    # --------------------------------------
    # VERIFY META SIGNATURE
    # --------------------------------------

    app_secret = os.environ.get("META_APP_SECRET", "").strip()

    if not app_secret:
        app.logger.error("WhatsApp webhook: META_APP_SECRET missing.")
        return jsonify({"error": "Webhook security not configured"}), 500

    signature = request.headers.get("X-Hub-Signature-256", "")

    if not signature.startswith("sha256="):
        return jsonify({"error": "Invalid signature"}), 403

    raw_body = request.get_data()

    expected_signature = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        raw_body,
        hashlib.sha256
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        return jsonify({"error": "Signature verification failed"}), 403

    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({"error": "Invalid payload"}), 400

    if data.get("object") != "whatsapp_business_account":
        return jsonify({"success": True}), 200

    db = None
    cur = None

    try:

        db = get_db_connection()
        cur = db.cursor(dictionary=True)

        ensure_whatsapp_tables(cur)

        for entry in data.get("entry", []):

            waba_id = str(entry.get("id", "")).strip()

            for change in entry.get("changes", []):

                if change.get("field") != "messages":
                    continue

                value = change.get("value", {})

                metadata = value.get("metadata", {})
                phone_number_id = str(
                    metadata.get("phone_number_id", "")
                ).strip()

                if not phone_number_id:
                    continue

                # Find the ABS company that owns this WhatsApp number.
                cur.execute("""
                    SELECT user_id, company_id, waba_id
                    FROM abs_whatsapp_accounts
                    WHERE phone_number_id = %s
                      AND connection_status = 'connected'
                    LIMIT 1
                """, (phone_number_id,))

                account = cur.fetchone()

                # Ignore numbers not connected to an ABS company.
                if not account:
                    app.logger.warning(
                        "WhatsApp event received for an unconnected number."
                    )
                    continue

                user_id = account["user_id"]
                company_id = account["company_id"]

                # --------------------------------------
                # INCOMING MESSAGES
                # --------------------------------------

                for message in value.get("messages", []):

                    message_id = str(
                        message.get("id", "")
                    ).strip()

                    if not message_id:
                        continue

                    message_type = str(
                        message.get("type", "unknown")
                    )[:40]

                    timestamp = message.get("timestamp")

                    try:
                        timestamp = int(timestamp)
                    except (TypeError, ValueError):
                        timestamp = None

                    event_identity = (
                        f"{message_id}:inbound:{timestamp or 0}"
                    )

                    event_hash = hashlib.sha256(
                        event_identity.encode("utf-8")
                    ).hexdigest()

                    cur.execute("""
                        INSERT IGNORE INTO abs_whatsapp_events (
                            company_id,
                            user_id,
                            waba_id,
                            phone_number_id,
                            message_id,
                            event_hash,
                            direction,
                            message_type,
                            message_status,
                            event_timestamp
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, 'inbound', %s, 'received', %s
                        )
                    """, (
                        company_id,
                        user_id,
                        waba_id,
                        phone_number_id,
                        message_id,
                        event_hash,
                        message_type,
                        timestamp
                    ))

                # --------------------------------------
                # OUTGOING MESSAGE STATUS EVENTS
                # --------------------------------------

                for status in value.get("statuses", []):

                    message_id = str(
                        status.get("id", "")
                    ).strip()

                    message_status = str(
                        status.get("status", "unknown")
                    ).lower()[:40]

                    if not message_id:
                        continue

                    timestamp = status.get("timestamp")

                    try:
                        timestamp = int(timestamp)
                    except (TypeError, ValueError):
                        timestamp = None

                    event_identity = (
                        f"{message_id}:{message_status}:{timestamp or 0}"
                    )

                    event_hash = hashlib.sha256(
                        event_identity.encode("utf-8")
                    ).hexdigest()

                    cur.execute("""
                        INSERT IGNORE INTO abs_whatsapp_events (
                            company_id,
                            user_id,
                            waba_id,
                            phone_number_id,
                            message_id,
                            event_hash,
                            direction,
                            message_type,
                            message_status,
                            event_timestamp
                        )
                        VALUES (
                            %s, %s, %s, %s, %s,
                            %s, 'outbound', 'unknown', %s, %s
                        )
                    """, (
                        company_id,
                        user_id,
                        waba_id,
                        phone_number_id,
                        message_id,
                        event_hash,
                        message_status,
                        timestamp
                    ))

        db.commit()

        return jsonify({"success": True}), 200

    except Exception:

        if db:
            db.rollback()

        app.logger.exception("WHATSAPP WEBHOOK PROCESSING ERROR")

        return jsonify({"error": "Webhook processing failed"}), 500

    finally:

        if cur:
            cur.close()

        if db:
            db.close()




# ==========================================
# WHATSAPP ANALYTICS - DASHBOARD
# ==========================================
@app.route("/whatsapp-analytics", methods=["GET"])
def whatsapp_analytics():

    company, response = get_company_context_or_redirect()
    if response:
        return response

    db = get_db_connection()
    cur = db.cursor(dictionary=True)

    try:
        ensure_whatsapp_tables(cur)

        # Only show WhatsApp accounts belonging to the active ABS company.
        cur.execute("""
            SELECT
                id, waba_id, phone_number_id, display_phone_number,
                business_name, connection_status, created_at, updated_at
            FROM abs_whatsapp_accounts
            WHERE user_id=%s AND company_id=%s
            ORDER BY updated_at DESC, id DESC
        """, (session["user_id"], company["id"]))
        whatsapp_accounts = cur.fetchall()
        selected_whatsapp_account = whatsapp_accounts[0] if whatsapp_accounts else None

        cur.execute("""
            SELECT
                COUNT(DISTINCT CASE WHEN direction='inbound' THEN message_id END) AS received,
                COUNT(DISTINCT CASE WHEN direction='outbound' THEN message_id END) AS sent,
                COUNT(DISTINCT CASE WHEN direction='outbound' AND message_status IN ('delivered','read') THEN message_id END) AS delivered,
                COUNT(DISTINCT CASE WHEN direction='outbound' AND message_status='read' THEN message_id END) AS `read`,
                COUNT(DISTINCT CASE WHEN direction='outbound' AND message_status='failed' THEN message_id END) AS failed
            FROM abs_whatsapp_events
            WHERE user_id=%s AND company_id=%s
        """, (session["user_id"], company["id"]))
        whatsapp_metrics = cur.fetchone() or {
            "received": 0, "sent": 0, "delivered": 0, "read": 0, "failed": 0
        }
        sent_total = int(whatsapp_metrics.get("sent") or 0)
        delivered_total = int(whatsapp_metrics.get("delivered") or 0)
        whatsapp_metrics["delivery_rate"] = round((delivered_total / sent_total) * 100, 1) if sent_total else None

        cur.execute("""
            SELECT DATE(FROM_UNIXTIME(event_timestamp)) AS activity_day,
                   SUM(CASE WHEN direction='inbound' THEN 1 ELSE 0 END) AS inbound,
                   SUM(CASE WHEN direction='outbound' THEN 1 ELSE 0 END) AS outbound
            FROM abs_whatsapp_events
            WHERE user_id=%s AND company_id=%s
              AND event_timestamp >= UNIX_TIMESTAMP(DATE_SUB(CURDATE(), INTERVAL 6 DAY))
            GROUP BY DATE(FROM_UNIXTIME(event_timestamp))
            ORDER BY activity_day ASC
        """, (session["user_id"], company["id"]))
        whatsapp_daily_activity = cur.fetchall()
        whatsapp_daily_activity = [
            {"label": str(row.get("activity_day") or ""),
             "inbound": int(row.get("inbound") or 0),
             "outbound": int(row.get("outbound") or 0)}
            for row in whatsapp_daily_activity
        ]

        cur.execute("""
            SELECT
                direction, phone_number_id, message_type,
                message_status, event_timestamp, created_at
            FROM abs_whatsapp_events
            WHERE user_id=%s AND company_id=%s
            ORDER BY COALESCE(event_timestamp, 0) DESC, id DESC
            LIMIT 50
        """, (session["user_id"], company["id"]))
        whatsapp_events = cur.fetchall()

        return _flask_render_template(
            "index.html",
            active_view="whatsapp_analytics",
            company=company,
            whatsapp_accounts=whatsapp_accounts,
            selected_whatsapp_account=selected_whatsapp_account,
            whatsapp_account=selected_whatsapp_account,
            whatsapp_metrics=whatsapp_metrics,
            whatsapp_daily_activity=whatsapp_daily_activity,
            whatsapp_events=whatsapp_events,
            user_name=session.get("user_name"),
            user_email=session.get("user_email")
        )

    finally:
        cur.close()
        db.close()


@app.route(
    "/expenses/add",
    methods=["POST"]
)


# 42. MONEY OUT PART — ADD / DELETE EXPENSES

def add_expense():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    expense_name = request.form.get(
        "expense_name",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        "0"
    ).strip()

    expense_date = request.form.get(
        "expense_date"
    )

    payment_method = request.form.get(
        "payment_method",
        ""
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    if (
        not expense_name
        or not amount
        or not expense_date
    ):

        flash(
            "Please fill in all required expense fields.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO expenses
            (
                user_id,
                expense_name,
                category,
                amount,
                expense_date,
                payment_method,
                description
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                user_id,
                expense_name,
                category,
                amount,
                expense_date,
                payment_method,
                description
            )
        )

        db.commit()

        flash(
            "Expense added successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "ADD EXPENSE ERROR:",
            e
        )

        flash(
            "Unable to add expense.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )











@app.route(
    "/expenses/delete/<int:expense_id>",
    methods=["POST"]
)
def delete_expense(expense_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            DELETE FROM expenses

            WHERE id = %s
            AND user_id = %s
            AND recurring_payment_id IS NULL
            """,
            (
                expense_id,
                user_id
            )
        )

        db.commit()

        flash(
            "Expense deleted successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE EXPENSE ERROR:",
            e
        )

        flash(
            "Unable to delete expense.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )

















@app.route(
    "/investments/add",
    methods=["POST"]
)


# 43. MONEY OUT PART — ADD / DELETE INVESTMENTS

def add_investment():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    investment_name = request.form.get(
        "investment_name",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        "0"
    ).strip()

    investment_date = request.form.get(
        "investment_date"
    )

    expected_return = request.form.get(
        "expected_return",
        "0"
    ).strip()

    status = request.form.get(
        "status",
        "Active"
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    if (
        not investment_name
        or not amount
        or not investment_date
    ):

        flash(
            "Please fill in all required investment fields.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO investments
            (
                user_id,
                investment_name,
                category,
                amount,
                investment_date,
                expected_return,
                status,
                description
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                user_id,
                investment_name,
                category,
                amount,
                investment_date,
                expected_return,
                status,
                description
            )
        )

        db.commit()

        flash(
            "Investment added successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "ADD INVESTMENT ERROR:",
            e
        )

        flash(
            "Unable to add investment.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )











@app.route(
    "/investments/delete/<int:investment_id>",
    methods=["POST"]
)
def delete_investment(investment_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            DELETE FROM investments

            WHERE id = %s
            AND user_id = %s
            """,
            (
                investment_id,
                user_id
            )
        )

        db.commit()

        flash(
            "Investment deleted successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE INVESTMENT ERROR:",
            e
        )

        flash(
            "Unable to delete investment.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )

















@app.route(
    "/recurring/add",
    methods=["POST"]
)


# 44. MONEY OUT PART — RECURRING PAYMENTS

def add_recurring_payment():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    payment_name = request.form.get(
        "payment_name",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    amount = request.form.get(
        "amount",
        "0"
    ).strip()

    frequency = request.form.get(
        "frequency",
        "Monthly"
    ).strip()

    start_date = request.form.get(
        "start_date"
    )

    end_date = request.form.get(
        "end_date"
    ) or None

    next_payment_date = request.form.get(
        "next_payment_date"
    )

    payment_method = request.form.get(
        "payment_method",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Active"
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    if (
        not payment_name
        or not amount
        or not start_date
        or not next_payment_date
    ):

        flash(
            "Please fill in all required recurring payment fields.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    if frequency not in (
        "Monthly",
        "Weekly",
        "Yearly"
    ):

        flash(
            "Invalid recurring payment frequency.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO recurring_payments
            (
                user_id,
                payment_name,
                category,
                amount,
                frequency,
                start_date,
                end_date,
                next_payment_date,
                payment_method,
                status,
                description
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                user_id,
                payment_name,
                category,
                amount,
                frequency,
                start_date,
                end_date,
                next_payment_date,
                payment_method,
                status,
                description
            )
        )

        db.commit()

        flash(
            "Recurring payment created successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "ADD RECURRING PAYMENT ERROR:",
            e
        )

        flash(
            "Unable to create recurring payment.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )










@app.route(
    "/recurring/delete/<int:payment_id>",
    methods=["POST"]
)
def delete_recurring_payment(payment_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            """
            DELETE FROM recurring_payments
            WHERE id = %s
            AND user_id = %s
            """,
            (
                payment_id,
                user_id
            )
        )

        db.commit()

        if cursor.rowcount > 0:

            flash(
                "Recurring payment stopped successfully.",
                "success"
            )

        else:

            flash(
                "Recurring payment was not found.",
                "error"
            )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE RECURRING ERROR:",
            e
        )

        flash(
            "Unable to stop recurring payment.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(url_for("items"))








# 45. RECURRING PAYMENT DATE AND PROCESSING HELPERS

def convert_to_date(value):

    """
    Convert MySQL date values into Python date objects.

    Supports:
    - datetime.date
    - datetime.datetime
    - YYYY-MM-DD strings
    - YYYY-MM-DD HH:MM:SS strings
    """

    if value is None:
        return None

    if isinstance(value, datetime):

        return value.date()

    if isinstance(value, date):

        return value

    if isinstance(value, str):

        value = value.strip()

        if not value:
            return None

        try:

            
            return datetime.fromisoformat(
                value.replace("Z", "+00:00")
            ).date()

        except ValueError:

            try:

                return date.fromisoformat(
                    value[:10]
                )

            except ValueError:

                raise ValueError(
                    f"Invalid recurring payment date: {value}"
                )

    raise TypeError(
        f"Unsupported date type: {type(value).__name__}"
    )












def process_recurring_payments(
    conn,
    cursor,
    user_id
):

    today = date.today()

    try:

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM recurring_payments
            WHERE user_id = %s
            AND status = 'Active'
            AND next_payment_date <= %s
            ORDER BY next_payment_date ASC
            """,
            (
                user_id,
                today
            )
        )

        recurring_payments = cursor.fetchall()

        
        
        

        for payment in recurring_payments:

            payment_id = payment["id"]

            payment_date = convert_to_date(
                payment["next_payment_date"]
            )

            end_date = convert_to_date(
                payment.get("end_date")
            )

            frequency = payment["frequency"]

            
            if payment_date is None:
                continue

            
            
            

            while payment_date <= today:

                
                
                

                if (
                    end_date is not None
                    and payment_date > end_date
                ):

                    cursor.execute(
                        """
                        UPDATE recurring_payments
                        SET status = 'Completed'
                        WHERE id = %s
                        AND user_id = %s
                        """,
                        (
                            payment_id,
                            user_id
                        )
                    )

                    break

                
                
                

                cursor.execute(
                    """
                    SELECT id
                    FROM recurring_payment_records
                    WHERE recurring_payment_id = %s
                    AND user_id = %s
                    AND payment_date = %s
                    LIMIT 1
                    """,
                    (
                        payment_id,
                        user_id,
                        payment_date
                    )
                )

                existing_record = cursor.fetchone()

                
                
                

                if not existing_record:

                    cursor.execute(
                        """
                        INSERT INTO recurring_payment_records
                        (
                            recurring_payment_id,
                            user_id,
                            payment_date,
                            amount,
                            status,
                            notes
                        )
                        VALUES
                        (
                            %s,
                            %s,
                            %s,
                            %s,
                            'Recorded',
                            %s
                        )
                        """,
                        (
                            payment_id,
                            user_id,
                            payment_date,
                            payment["amount"],
                            "Automatically recorded recurring payment"
                        )
                    )

                    
                    
                    

                    cursor.execute(
                        """
                        INSERT INTO expenses
                        (
                            user_id,
                            expense_name,
                            category,
                            amount,
                            expense_date,
                            payment_method,
                            description,
                            recurring_payment_id
                        )
                        VALUES
                        (
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s,
                            %s
                        )
                        """,
                        (
                            user_id,
                            payment["payment_name"],
                            payment["category"],
                            payment["amount"],
                            payment_date,
                            payment["payment_method"],
                            "Automatically recorded from recurring payment",
                            payment_id
                        )
                    )

                
                
                

                if frequency == "Monthly":

                    cursor.execute(
                        """
                        SELECT DATE_ADD(
                            %s,
                            INTERVAL 1 MONTH
                        ) AS next_date
                        """,
                        (payment_date,)
                    )

                elif frequency == "Weekly":

                    cursor.execute(
                        """
                        SELECT DATE_ADD(
                            %s,
                            INTERVAL 1 WEEK
                        ) AS next_date
                        """,
                        (payment_date,)
                    )

                elif frequency == "Yearly":

                    cursor.execute(
                        """
                        SELECT DATE_ADD(
                            %s,
                            INTERVAL 1 YEAR
                        ) AS next_date
                        """,
                        (payment_date,)
                    )

                else:

                    
                    print(
                        f"Unsupported recurring payment frequency "
                        f"'{frequency}' for payment ID {payment_id}."
                    )

                    break

                next_date_result = cursor.fetchone()

                if not next_date_result:

                    raise RuntimeError(
                        f"Could not calculate the next payment date "
                        f"for recurring payment ID {payment_id}."
                    )

                next_payment_date = convert_to_date(
                    next_date_result["next_date"]
                )

                if next_payment_date is None:

                    raise RuntimeError(
                        f"Next payment date is missing for "
                        f"recurring payment ID {payment_id}."
                    )

                
                if next_payment_date <= payment_date:

                    raise RuntimeError(
                        f"Next payment date did not advance for "
                        f"recurring payment ID {payment_id}."
                    )

                payment_date = next_payment_date

            
            
            

            cursor.execute(
                """
                UPDATE recurring_payments
                SET next_payment_date = %s
                WHERE id = %s
                AND user_id = %s
                """,
                (
                    payment_date,
                    payment_id,
                    user_id
                )
            )

        
        
        

        conn.commit()

    except Exception:

        conn.rollback()

        
        import traceback

        print(
            "PROCESS RECURRING PAYMENTS ERROR:"
        )

        traceback.print_exc()

        
        raise









































# 46. LOAN MANAGEMENT — DATABASE TABLES AND CALCULATIONS

def ensure_loan_tables(cursor):
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS business_loans (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            loan_number VARCHAR(60) NOT NULL,
            borrower_name VARCHAR(180) NOT NULL,
            customer_id BIGINT NULL,
            loan_duration_label VARCHAR(30) NULL,
            duration_days INT NOT NULL DEFAULT 0,
            id_number VARCHAR(100) NULL,
            phone VARCHAR(60) NULL,
            email VARCHAR(180) NULL,
            address TEXT NULL,
            amount_requested DECIMAL(15,2) NOT NULL DEFAULT 0,
            principal DECIMAL(15,2) NOT NULL DEFAULT 0,
            interest_rate DECIMAL(9,4) NOT NULL DEFAULT 0,
            interest_type VARCHAR(30) NOT NULL DEFAULT 'Flat',
            duration_months INT NOT NULL DEFAULT 1,
            repayment_frequency VARCHAR(30) NOT NULL DEFAULT 'Monthly',
            total_interest DECIMAL(15,2) NOT NULL DEFAULT 0,
            total_repayable DECIMAL(15,2) NOT NULL DEFAULT 0,
            installment_amount DECIMAL(15,2) NOT NULL DEFAULT 0,
            loan_status VARCHAR(30) NOT NULL DEFAULT 'Pending',
            application_date DATE NULL,
            approval_date DATE NULL,
            first_payment_date DATE NULL,
            amount_disbursed DECIMAL(15,2) NOT NULL DEFAULT 0,
            disbursement_date DATE NULL,
            payment_method VARCHAR(40) NULL,
            transaction_reference VARCHAR(120) NULL,
            amount_repaid DECIMAL(15,2) NOT NULL DEFAULT 0,
            principal_recovered DECIMAL(15,2) NOT NULL DEFAULT 0,
            interest_collected DECIMAL(15,2) NOT NULL DEFAULT 0,
            penalty_collected DECIMAL(15,2) NOT NULL DEFAULT 0,
            principal_outstanding DECIMAL(15,2) NOT NULL DEFAULT 0,
            interest_outstanding DECIMAL(15,2) NOT NULL DEFAULT 0,
            total_outstanding DECIMAL(15,2) NOT NULL DEFAULT 0,
            next_payment_date DATE NULL,
            notes TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
            UNIQUE KEY uq_business_loan_user_number (user_id, loan_number),
            INDEX idx_business_loan_user_status (user_id, loan_status),
            INDEX idx_business_loan_due (user_id, next_payment_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS business_loan_repayments (
            id INT AUTO_INCREMENT PRIMARY KEY,
            loan_id INT NOT NULL,
            user_id INT NOT NULL,
            payment_date DATE NOT NULL,
            amount_received DECIMAL(15,2) NOT NULL DEFAULT 0,
            amount_paid DECIMAL(15,2) NOT NULL DEFAULT 0,
            principal_paid DECIMAL(15,2) NOT NULL DEFAULT 0,
            interest_paid DECIMAL(15,2) NOT NULL DEFAULT 0,
            penalty_paid DECIMAL(15,2) NOT NULL DEFAULT 0,
            payment_method VARCHAR(40) NULL,
            transaction_reference VARCHAR(120) NULL,
            payment_reference VARCHAR(120) NULL,
            notes TEXT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_loan_repayment_user (user_id),
            INDEX idx_loan_repayment_loan (loan_id),
            INDEX idx_loan_repayment_date (payment_date)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)

    
    
    loan_columns = {
        "loan_number": "VARCHAR(60) NULL",
        "borrower_name": "VARCHAR(180) NOT NULL DEFAULT ''",
        "customer_id": "BIGINT NULL",
        "loan_duration_label": "VARCHAR(30) NULL",
        "duration_days": "INT NOT NULL DEFAULT 0",
        "id_number": "VARCHAR(100) NULL",
        "phone": "VARCHAR(60) NULL",
        "email": "VARCHAR(180) NULL",
        "address": "TEXT NULL",
        "amount_requested": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "principal": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "interest_rate": "DECIMAL(9,4) NOT NULL DEFAULT 0",
        "interest_type": "VARCHAR(30) NOT NULL DEFAULT 'Flat'",
        "duration_months": "INT NOT NULL DEFAULT 1",
        "repayment_frequency": "VARCHAR(30) NOT NULL DEFAULT 'Monthly'",
        "total_interest": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "total_repayable": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "installment_amount": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "loan_status": "VARCHAR(30) NOT NULL DEFAULT 'Pending'",
        "application_date": "DATE NULL",
        "approval_date": "DATE NULL",
        "first_payment_date": "DATE NULL",
        "amount_disbursed": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "disbursement_date": "DATE NULL",
        "payment_method": "VARCHAR(40) NULL",
        "transaction_reference": "VARCHAR(120) NULL",
        "amount_repaid": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "principal_recovered": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "interest_collected": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "penalty_collected": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "principal_outstanding": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "interest_outstanding": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "total_outstanding": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "next_payment_date": "DATE NULL",
        "notes": "TEXT NULL",
        "updated_at": "TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"
    }
    cursor.execute("SHOW COLUMNS FROM business_loans")
    existing = {(row.get("Field") if isinstance(row, dict) else row[0]) for row in cursor.fetchall()}
    for column, definition in loan_columns.items():
        if column not in existing:
            cursor.execute(f"ALTER TABLE business_loans ADD COLUMN `{column}` {definition}")
    
    cursor.execute("ALTER TABLE business_loans MODIFY COLUMN repayment_frequency VARCHAR(30) NOT NULL DEFAULT 'Monthly'")

    repayment_columns = {
        "amount_received": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "amount_paid": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "principal_paid": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "interest_paid": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "penalty_paid": "DECIMAL(15,2) NOT NULL DEFAULT 0",
        "payment_date": "DATE NULL",
        "payment_method": "VARCHAR(40) NULL",
        "transaction_reference": "VARCHAR(120) NULL",
        "notes": "TEXT NULL"
    }
    cursor.execute("SHOW COLUMNS FROM business_loan_repayments")
    existing = {(row.get("Field") if isinstance(row, dict) else row[0]) for row in cursor.fetchall()}
    for column, definition in repayment_columns.items():
        if column not in existing:
            cursor.execute(f"ALTER TABLE business_loan_repayments ADD COLUMN `{column}` {definition}")


def _loan_date(value, fallback=None):
    value = (value or "").strip()
    if not value:
        return fallback
    return datetime.strptime(value, "%Y-%m-%d").date()


def _loan_due_date(start_date, frequency, duration_days=0, duration_months=1):
    if not start_date:
        return None
    if int(duration_days or 0) > 0:
        return start_date + timedelta(days=int(duration_days))
    frequency = (frequency or "Monthly").lower()
    if frequency == "daily":
        return start_date + timedelta(days=1)
    if frequency == "weekly":
        return start_date + timedelta(days=7)
    if frequency == "biweekly":
        return start_date + timedelta(days=14)
    months_to_add = max(1, int(duration_months or 1))
    month_index = start_date.month - 1 + months_to_add
    year = start_date.year + month_index // 12
    month = month_index % 12 + 1
    import calendar
    day = min(start_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _calculate_loan_totals(principal, rate, interest_type, months, frequency):
    principal = round(float(principal), 2)
    rate = max(0.0, float(rate))
    months = max(1, int(months))
    frequency = (frequency or "Monthly").lower()
    periods_per_month = {"daily": 30.4375, "weekly": 4.345, "biweekly": 2.1725, "monthly": 1}
    if frequency == "once-off":
        periods = 1
    else:
        periods = max(1, round(months * periods_per_month.get(frequency, 1)))
    if interest_type == "Reducing Balance":
        annual_rate = rate / 100.0
        period_rate = annual_rate / {"daily": 365, "weekly": 52, "biweekly": 26, "monthly": 12, "once-off": 1}.get(frequency, 12)
        if period_rate == 0:
            installment = principal / periods
            total = principal
        else:
            installment = principal * period_rate / (1 - (1 + period_rate) ** (-periods))
            total = installment * periods
        interest = max(0.0, total - principal)
    else:
        interest = principal * rate / 100.0
        total = principal + interest
        installment = total / periods
    return round(interest, 2), round(total, 2), round(installment, 2)









@app.route("/items")


# 47. ITEMS / INVENTORY PAGE — PRODUCTS AND SERVICES

def items():

    
    
    

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        
        
        

        db = get_db_connection()

        if db is None:
            raise RuntimeError(
                "Database connection could not be established."
            )

        cursor = db.cursor(dictionary=True)

        
        ensure_loan_tables(cursor)
        db.commit()

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

        
        
        

        
        try:

            process_recurring_payments(
                db,
                cursor,
                user_id
            )

        except Exception as recurring_error:

            print(
                "\nRECURRING PAYMENT PROCESSING ERROR:",
                str(recurring_error)
            )

            import traceback
            traceback.print_exc()

            
            try:
                db.rollback()
            except Exception:
                pass

            
            try:
                cursor.close()
            except Exception:
                pass

            cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM inventory
            WHERE user_id = %s
            ORDER BY created_at DESC
            """,
            (user_id,)
        )

        inventory = cursor.fetchall()

        
        
        

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total,
                COALESCE(
                    SUM(
                        CASE
                            WHEN item_type = 'Product'
                            THEN 1 ELSE 0
                        END
                    ),
                    0
                ) AS total_products,
                COALESCE(
                    SUM(
                        CASE
                            WHEN item_type = 'Service'
                            THEN 1 ELSE 0
                        END
                    ),
                    0
                ) AS total_services,
                COALESCE(
                    SUM(
                        CASE
                            WHEN item_type = 'Product'
                             AND quantity > 0
                             AND quantity <= low_stock_level
                            THEN 1 ELSE 0
                        END
                    ),
                    0
                ) AS low_stock,
                COALESCE(
                    SUM(
                        CASE
                            WHEN item_type = 'Product'
                             AND quantity <= 0
                            THEN 1 ELSE 0
                        END
                    ),
                    0
                ) AS out_of_stock,
                COALESCE(
                    SUM(
                        CASE
                            WHEN item_type = 'Product'
                            THEN quantity * cost_price
                            ELSE 0
                        END
                    ),
                    0
                ) AS inventory_value
            FROM inventory
            WHERE user_id = %s
            """,
            (user_id,)
        )

        inventory_stats = cursor.fetchone() or {}

        total_items = inventory_stats.get("total", 0)
        total_products = inventory_stats.get("total_products", 0)
        total_services = inventory_stats.get("total_services", 0)
        low_stock = inventory_stats.get("low_stock", 0)
        out_of_stock = inventory_stats.get("out_of_stock", 0)
        inventory_value = inventory_stats.get("inventory_value", 0)

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM expenses
            WHERE user_id = %s
            ORDER BY expense_date DESC, id DESC
            """,
            (user_id,)
        )

        expenses = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                COALESCE(SUM(amount), 0) AS total_expenses,
                COALESCE(
                    SUM(
                        CASE
                            WHEN MONTH(expense_date) = MONTH(CURRENT_DATE())
                             AND YEAR(expense_date) = YEAR(CURRENT_DATE())
                            THEN amount
                            ELSE 0
                        END
                    ),
                    0
                ) AS month_expenses,
                COUNT(*) AS expense_count
            FROM expenses
            WHERE user_id = %s
            """,
            (user_id,)
        )

        expense_stats = cursor.fetchone() or {}

        total_expenses = expense_stats.get("total_expenses", 0)
        month_expenses = expense_stats.get("month_expenses", 0)
        expense_count = expense_stats.get("expense_count", 0)

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM investments
            WHERE user_id = %s
            ORDER BY investment_date DESC, id DESC
            """,
            (user_id,)
        )

        investments = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                COALESCE(SUM(amount), 0) AS total_investments,
                COALESCE(SUM(expected_return), 0) AS expected_returns,
                COUNT(*) AS investment_count
            FROM investments
            WHERE user_id = %s
            """,
            (user_id,)
        )

        investment_stats = cursor.fetchone() or {}

        total_investments = investment_stats.get(
            "total_investments", 0
        )

        expected_returns = investment_stats.get(
            "expected_returns", 0
        )

        investment_count = investment_stats.get(
            "investment_count", 0
        )

        
        
        

        cursor.execute(
            """
            SELECT *
            FROM recurring_payments
            WHERE user_id = %s
            ORDER BY next_payment_date ASC, id DESC
            """,
            (user_id,)
        )

        recurring_payments = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                COUNT(
                    CASE
                        WHEN status = 'Active' THEN 1
                    END
                ) AS recurring_count,

                COALESCE(
                    SUM(
                        CASE
                            WHEN status <> 'Active' THEN 0
                            WHEN frequency = 'Monthly' THEN amount
                            WHEN frequency = 'Weekly' THEN amount * 4.3333
                            WHEN frequency = 'Yearly' THEN amount / 12
                            ELSE 0
                        END
                    ),
                    0
                ) AS monthly_recurring

            FROM recurring_payments
            WHERE user_id = %s
            """,
            (user_id,)
        )

        recurring_stats = cursor.fetchone() or {}

        recurring_count = recurring_stats.get("recurring_count", 0)
        monthly_recurring = recurring_stats.get("monthly_recurring", 0)

        
        
        

        cursor.execute(
            """
            SELECT
                id,
                'Expense' AS record_type,
                expense_name AS record_name,
                category,
                expense_date AS record_date,
                payment_method,
                amount,
                description
            FROM expenses
            WHERE user_id = %s

            UNION ALL

            SELECT
                id,
                'Investment' AS record_type,
                investment_name AS record_name,
                category,
                investment_date AS record_date,
                NULL AS payment_method,
                amount,
                description
            FROM investments
            WHERE user_id = %s

            ORDER BY record_date DESC
            """,
            (user_id, user_id)
        )

        money_out_records = cursor.fetchall()

        
        
        

        cursor.execute( """ SELECT (SELECT COALESCE(SUM(amount), 0)FROM expenses WHERE user_id = %s)+(SELECT COALESCE(SUM(amount), 0)FROM investments WHERE user_id = %s) AS total
            """,
            (user_id, user_id)
        )

        money_out_stats = cursor.fetchone() or {}
        total_money_out = money_out_stats.get("total", 0)

        
        
        cursor.execute("""
            SELECT id, name, email, phone, company_name, address, city, country
            FROM customers
            WHERE user_id = %s
            ORDER BY name ASC
        """, (user_id,))
        loan_customers = cursor.fetchall() or []

        cursor.execute("""
            SELECT l.*,
                   COALESCE(l.disbursement_date, l.application_date) AS loan_taken_date,
                   COALESCE(
                       l.first_payment_date,
                       CASE
                           WHEN l.disbursement_date IS NULL THEN NULL
                           WHEN COALESCE(l.duration_days, 0) > 0
                               THEN DATE_ADD(l.disbursement_date, INTERVAL l.duration_days DAY)
                           ELSE DATE_ADD(l.disbursement_date, INTERVAL GREATEST(COALESCE(l.duration_months, 1), 1) MONTH)
                       END
                   ) AS loan_return_date,
                   CASE WHEN l.next_payment_date < CURRENT_DATE()
                              AND COALESCE(l.total_outstanding, 0) > 0
                        THEN 'Overdue' ELSE l.loan_status END AS loan_status,
                   COALESCE(l.principal_outstanding, 0) AS principal_outstanding,
                   COALESCE(l.interest_outstanding, 0) AS interest_outstanding,
                   COALESCE(l.total_outstanding, 0) AS total_outstanding
            FROM business_loans l
            WHERE l.user_id = %s
            ORDER BY l.id DESC
        """, (user_id,))
        loan_records = cursor.fetchall()
        loan_applications = [x for x in loan_records if x.get("loan_status") == "Pending"]
        approved_loans = [x for x in loan_records if x.get("loan_status") in ("Approved", "Active", "Completed", "Overdue")]
        disbursed_loans = [x for x in loan_records if float(x.get("amount_disbursed") or 0) > 0]
        overdue_loans = [x for x in loan_records if x.get("loan_status") == "Overdue"]

        cursor.execute("""
            SELECT r.*, l.loan_number, l.borrower_name
            FROM business_loan_repayments r
            INNER JOIN business_loans l ON l.id = r.loan_id AND l.user_id = r.user_id
            WHERE r.user_id = %s
            ORDER BY r.payment_date DESC, r.id DESC
        """, (user_id,))
        loan_repayments = cursor.fetchall()

        cursor.execute("""
            SELECT
                COALESCE(SUM(amount_disbursed), 0) AS total_loans_issued,
                COALESCE(SUM(principal_recovered), 0) AS total_principal_recovered,
                COALESCE(SUM(principal_outstanding), 0) AS outstanding_principal,
                COALESCE(SUM(interest_collected), 0) AS interest_collected_total,
                COALESCE(SUM(interest_outstanding), 0) AS outstanding_interest,
                COALESCE(SUM(CASE WHEN next_payment_date < CURRENT_DATE()
                    AND total_outstanding > 0 THEN total_outstanding ELSE 0 END), 0) AS overdue_amount,
                SUM(CASE WHEN loan_status = 'Active' AND total_outstanding > 0 THEN 1 ELSE 0 END) AS active_loan_count
            FROM business_loans WHERE user_id = %s
        """, (user_id,))
        loan_stats = cursor.fetchone() or {}
        total_lending_capital = float(total_investments or 0)
        principal_returned = float(loan_stats.get("total_principal_recovered") or 0)
        principal_disbursed = float(loan_stats.get("total_loans_issued") or 0)
        available_loan_funds = max(0.0, total_lending_capital + principal_returned - principal_disbursed)


        
        
        today = date.today()
        default_interest_start = date(today.year, 1, 1)
        interest_start = default_interest_start
        interest_end = today
        try:
            requested_start = (request.args.get("interest_start") or "").strip()
            requested_end = (request.args.get("interest_end") or "").strip()
            if requested_start:
                interest_start = date.fromisoformat(requested_start)
            if requested_end:
                interest_end = date.fromisoformat(requested_end)
            if interest_start > interest_end:
                interest_start, interest_end = interest_end, interest_start
        except (TypeError, ValueError):
            interest_start = default_interest_start
            interest_end = today

        cursor.execute("""
            SELECT DATE_FORMAT(payment_date, '%Y-%m') AS month_key,
                   COALESCE(SUM(interest_paid), 0) AS monthly_interest
            FROM business_loan_repayments
            WHERE user_id = %s
              AND payment_date >= %s
              AND payment_date <= %s
            GROUP BY DATE_FORMAT(payment_date, '%Y-%m')
            ORDER BY month_key ASC
        """, (user_id, interest_start, interest_end))
        interest_month_rows = cursor.fetchall() or []
        interest_month_map = {
            row["month_key"]: float(row.get("monthly_interest") or 0)
            for row in interest_month_rows
        }

        
        monthly_interest_report = []
        month_pointer = date(interest_start.year, interest_start.month, 1)
        last_month = date(interest_end.year, interest_end.month, 1)
        while month_pointer <= last_month:
            month_key = month_pointer.strftime("%Y-%m")
            monthly_interest_report.append({
                "month_key": month_key,
                "month_label": month_pointer.strftime("%B %Y"),
                "monthly_interest": interest_month_map.get(month_key, 0.0)
            })
            if month_pointer.month == 12:
                month_pointer = date(month_pointer.year + 1, 1, 1)
            else:
                month_pointer = date(month_pointer.year, month_pointer.month + 1, 1)

        monthly_interest_total = sum(
            row["monthly_interest"] for row in monthly_interest_report
        )

        
        
        profit_start = date(today.year, 1, 1)
        profit_end = today
        profit_cycle_day = 1
        try:
            if request.args.get("profit_start"):
                profit_start = date.fromisoformat(request.args["profit_start"])
            if request.args.get("profit_end"):
                profit_end = date.fromisoformat(request.args["profit_end"])
            profit_cycle_day = int(request.args.get("profit_cycle_day", "1"))
            if not 1 <= profit_cycle_day <= 31:
                raise ValueError("Invalid cycle day")
            if profit_start > profit_end:
                profit_start, profit_end = profit_end, profit_start
        except (TypeError, ValueError):
            profit_start, profit_end, profit_cycle_day = date(today.year, 1, 1), today, 1

        cursor.execute("""
            SELECT payment_date, COALESCE(SUM(interest_paid),0) AS interest_amount,
                   COALESCE(SUM(penalty_paid),0) AS penalty_amount
            FROM business_loan_repayments
            WHERE user_id=%s AND payment_date >= %s AND payment_date <= %s
            GROUP BY payment_date ORDER BY payment_date
        """, (user_id, profit_start, profit_end))
        profit_payment_rows = cursor.fetchall() or []

        def cycle_date(year, month, day_number):
            return date(year, month, min(day_number, calendar.monthrange(year, month)[1]))

        anchor = cycle_date(profit_start.year, profit_start.month, profit_cycle_day)
        if anchor > profit_start:
            previous_month = 12 if profit_start.month == 1 else profit_start.month - 1
            previous_year = profit_start.year - 1 if profit_start.month == 1 else profit_start.year
            anchor = cycle_date(previous_year, previous_month, profit_cycle_day)

        loan_profit_periods = []
        period_interest_total = period_penalty_total = 0.0
        while anchor <= profit_end:
            next_month = 1 if anchor.month == 12 else anchor.month + 1
            next_year = anchor.year + 1 if anchor.month == 12 else anchor.year
            next_anchor = cycle_date(next_year, next_month, profit_cycle_day)
            interest_amount = penalty_amount = 0.0
            for payment in profit_payment_rows:
                payment_day = payment.get("payment_date")
                if isinstance(payment_day, datetime):
                    payment_day = payment_day.date()
                elif isinstance(payment_day, str):
                    try:
                        payment_day = date.fromisoformat(payment_day[:10])
                    except ValueError:
                        continue
                if payment_day and anchor <= payment_day < next_anchor:
                    interest_amount += float(payment.get("interest_amount") or 0)
                    penalty_amount += float(payment.get("penalty_amount") or 0)
            if next_anchor > profit_start and anchor <= profit_end:
                period_interest_total += interest_amount
                period_penalty_total += penalty_amount
                loan_profit_periods.append({
                    "label": f"{anchor.strftime('%d %b %Y')} – {next_anchor.strftime('%d %b %Y')}",
                    "interest": round(interest_amount, 2),
                    "penalties": round(penalty_amount, 2),
                    "profit": round(interest_amount + penalty_amount, 2)
                })
            anchor = next_anchor

        loan_period_interest_total = round(period_interest_total, 2)
        loan_period_penalty_total = round(period_penalty_total, 2)
        loan_period_profit_total = round(period_interest_total + period_penalty_total, 2)


        return render_template(
            "items.html",

            company=company,

            user_name=session.get("user_name"),
            user_email=session.get("user_email"),

            
            inventory=inventory,
            total_items=total_items,
            total_products=total_products,
            total_services=total_services,
            low_stock=low_stock,
            out_of_stock=out_of_stock,
            inventory_value=inventory_value,

            
            expenses=expenses,
            total_expenses=total_expenses,
            month_expenses=month_expenses,
            expense_count=expense_count,

            
            investments=investments,
            total_investments=total_investments,
            expected_returns=expected_returns,
            investment_count=investment_count,

            
            recurring_payments=recurring_payments,
            recurring_count=recurring_count,
            monthly_recurring=monthly_recurring,

            
            money_out_records=money_out_records,
            total_money_out=total_money_out,

            
            loan_records=loan_records,
            loan_customers=loan_customers,
            loan_applications=loan_applications,
            approved_loans=approved_loans,
            disbursed_loans=disbursed_loans,
            loan_repayments=loan_repayments,
            overdue_loans=overdue_loans,
            total_loans_issued=loan_stats.get("total_loans_issued", 0),
            available_loan_funds=available_loan_funds,
            profit_start=profit_start.isoformat(),
            profit_end=profit_end.isoformat(),
            profit_cycle_day=profit_cycle_day,
            loan_profit_periods=loan_profit_periods,
            loan_period_interest_total=loan_period_interest_total,
            loan_period_penalty_total=loan_period_penalty_total,
            loan_period_profit_total=loan_period_profit_total,
            total_principal_recovered=loan_stats.get("total_principal_recovered", 0),
            outstanding_principal=loan_stats.get("outstanding_principal", 0),
            interest_collected_total=loan_stats.get("interest_collected_total", 0),
            outstanding_interest=loan_stats.get("outstanding_interest", 0),
            monthly_interest_report=monthly_interest_report,
            monthly_interest_total=monthly_interest_total,
            interest_start=interest_start.isoformat(),
            interest_end=interest_end.isoformat(),
            overdue_amount=loan_stats.get("overdue_amount", 0),
            active_loan_count=loan_stats.get("active_loan_count", 0),
            today_date=date.today().isoformat(),
            today_date_obj=date.today()
        )

    except Exception as e:

        
        
        

        import traceback

        print("\n")
        print("=" * 70)
        print("ALTAIR BUSINESS SUITE - ITEMS PAGE ERROR")
        print("=" * 70)

        print("ERROR MESSAGE:", str(e))
        traceback.print_exc()

        print("=" * 70)
        print("\n")

        
        if db is not None:
            try:
                db.rollback()
            except Exception:
                pass

        
        flash(f"INVENTORY ERROR: {str(e)}","error")

        return render_template(
            "items.html",

            company=None,
            user_name=session.get("user_name"),
            user_email=session.get("user_email"),

            
            inventory=[],
            total_items=0,
            total_products=0,
            total_services=0,
            low_stock=0,
            out_of_stock=0,
            inventory_value=0,

            
            expenses=[],
            total_expenses=0,
            month_expenses=0,
            expense_count=0,

            
            investments=[],
            total_investments=0,
            expected_returns=0,
            investment_count=0,

            
            recurring_payments=[],
            recurring_count=0,
            monthly_recurring=0,

            
            money_out_records=[],
            total_money_out=0,

            
            loan_records=[], loan_customers=[], loan_applications=[], approved_loans=[],
            disbursed_loans=[], loan_repayments=[], overdue_loans=[],
            total_loans_issued=0, available_loan_funds=0,
            profit_start=date(date.today().year, 1, 1).isoformat(),
            profit_end=date.today().isoformat(), profit_cycle_day=1,
            loan_profit_periods=[], loan_period_interest_total=0,
            loan_period_penalty_total=0, loan_period_profit_total=0,
            total_principal_recovered=0,
            outstanding_principal=0, interest_collected_total=0,
            outstanding_interest=0, overdue_amount=0, active_loan_count=0,
            monthly_interest_report=[], monthly_interest_total=0,
            interest_start=date(date.today().year, 1, 1).isoformat(),
            interest_end=date.today().isoformat(),
            today_date=date.today().isoformat(), today_date_obj=date.today()
        )

    finally:

        
        
        

        if cursor is not None:
            try:
                cursor.close()
            except Exception as close_error:
                print(
                    "ITEMS CURSOR CLOSE ERROR:",
                    close_error
                )

        if db is not None:
            try:
                db.close()
            except Exception as close_error:
                print(
                    "ITEMS DATABASE CLOSE ERROR:",
                    close_error
                )











@app.route("/business-loans/add", methods=["POST"])


# 48. LOAN MANAGEMENT — ADD AND DISBURSE BUSINESS LOANS

def add_business_loan():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]
    db = None
    cursor = None
    try:
        customer_id = int(request.form.get("customer_id", "0") or 0)
        if customer_id <= 0:
            raise ValueError("Select a customer already saved in Customers.")
        amount_requested = float(request.form.get("amount_requested", "0") or 0)
        principal = float(request.form.get("principal", "0") or 0)
        rate = float(request.form.get("interest_rate", "0") or 0)
        duration_choice = (request.form.get("loan_duration") or "1_month").strip()
        duration_days = 14 if duration_choice == "14_days" else 0
        duration_months = 1 if duration_choice in ("14_days", "1_month") else int(duration_choice.replace("_months", ""))
        duration_label = "2 Weeks" if duration_choice == "14_days" else ("1 Month" if duration_choice == "1_month" else f"{duration_months} Months")
        months = duration_months
        if amount_requested <= 0 or principal < 0 or rate < 0 or months < 1:
            raise ValueError("Enter valid loan amounts, interest and duration.")
        if principal > amount_requested:
            raise ValueError("Approved principal cannot be greater than the amount requested.")
        interest_type = request.form.get("interest_type", "Flat")
        if interest_type not in ("Flat", "Reducing Balance"):
            interest_type = "Flat"
        frequency = request.form.get("repayment_frequency", "Monthly")
        if duration_choice in ("14_days", "1_month"):
            frequency = "Once-off"
        elif frequency not in ("Daily", "Weekly", "Biweekly", "Monthly"):
            frequency = "Monthly"
        status = request.form.get("loan_status", "Pending")
        if status not in ("Pending", "Approved", "Active"):
            status = "Pending"
        if status != "Pending" and principal <= 0:
            raise ValueError("Enter the approved principal before approving the loan.")
        total_interest, total_repayable, installment = _calculate_loan_totals(
            principal, rate, interest_type, months, frequency
        )
        today = date.today()
        application_date = _loan_date(request.form.get("application_date"), today)
        approval_date = _loan_date(request.form.get("approval_date"), today if status in ("Approved", "Active") else None)
        first_payment_date = _loan_date(request.form.get("first_payment_date"), None)
        amount_disbursed = float(request.form.get("amount_disbursed", "0") or 0)
        disbursement_date = _loan_date(request.form.get("disbursement_date"), None)
        if amount_disbursed < 0 or amount_disbursed > principal:
            raise ValueError("Disbursed amount must be between zero and the approved principal.")
        if amount_disbursed > 0:
            if status == "Pending":
                raise ValueError("Approve the loan before recording a disbursement.")
            status = "Active"
            disbursement_date = disbursement_date or today
            first_payment_date = first_payment_date or _loan_due_date(disbursement_date, frequency, duration_days, months)
        elif status == "Active":
            status = "Approved"
        next_payment_date = first_payment_date if amount_disbursed > 0 else None
        loan_number = "LN-{}-{}".format(user_id, datetime.now().strftime("%y%m%d%H%M%S%f"))

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        ensure_loan_tables(cursor)
        cursor.execute("SELECT id, name, email, phone, address FROM customers WHERE id=%s AND user_id=%s LIMIT 1", (customer_id, user_id))
        selected_customer = cursor.fetchone()
        if not selected_customer:
            raise ValueError("The selected customer was not found in your Customers list.")
        borrower_name = selected_customer.get("name") or ""
        cursor.execute("""
            INSERT INTO business_loans (
                user_id, loan_number, borrower_name, customer_id, loan_duration_label, duration_days, id_number, phone, email, address,
                amount_requested, principal, interest_rate, interest_type, duration_months,
                repayment_frequency, total_interest, total_repayable, installment_amount,
                loan_status, application_date, approval_date, first_payment_date,
                amount_disbursed, disbursement_date, payment_method, transaction_reference,
                principal_outstanding, interest_outstanding, total_outstanding,
                next_payment_date, notes
            ) VALUES (
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            )
        """, (
            user_id, loan_number, borrower_name, customer_id, duration_label, duration_days,
            "", selected_customer.get("phone") or "", selected_customer.get("email") or "", selected_customer.get("address") or "",
            amount_requested, principal, rate, interest_type, months, frequency,
            total_interest, total_repayable, installment, status, application_date,
            approval_date, first_payment_date, amount_disbursed, disbursement_date,
            request.form.get("payment_method", "").strip(),
            request.form.get("transaction_reference", "").strip(),
            principal if amount_disbursed > 0 else 0,
            total_interest if amount_disbursed > 0 else 0,
            (principal + total_interest) if amount_disbursed > 0 else 0,
            next_payment_date, request.form.get("notes", "").strip()
        ))
        db.commit()
        flash("Loan {} saved successfully.".format(loan_number), "success")
    except ValueError as exc:
        if db:
            db.rollback()
        flash(str(exc), "error")
    except Exception as exc:
        if db:
            db.rollback()
        app.logger.exception("ADD BUSINESS LOAN ERROR: %s", exc)
        flash("Could not save the loan. Check the database columns and server logs.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    return redirect(url_for("items") + "#loanManagementTab")


@app.route("/business-loans/<int:loan_id>/disburse", methods=["POST"])
def disburse_business_loan(loan_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]
    db = None
    cursor = None
    try:
        amount = float(request.form.get("amount_disbursed", "0") or 0)
        disbursement_date = _loan_date(request.form.get("disbursement_date"), date.today())
        first_payment_date = _loan_date(request.form.get("first_payment_date"), None)
        if amount <= 0:
            raise ValueError("Enter a valid disbursement amount.")
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        ensure_loan_tables(cursor)
        cursor.execute("SELECT * FROM business_loans WHERE id=%s AND user_id=%s FOR UPDATE", (loan_id, user_id))
        loan = cursor.fetchone()
        if not loan:
            raise ValueError("Loan not found for this business.")
        if loan.get("loan_status") != "Approved":
            raise ValueError("Only approved loans can be disbursed.")
        principal = float(loan.get("principal") or 0)
        if amount > principal:
            raise ValueError("Disbursement cannot exceed the approved principal.")
        frequency = loan.get("repayment_frequency") or "Monthly"
        first_payment_date = first_payment_date or _loan_due_date(
            disbursement_date,
            frequency,
            loan.get("duration_days") or 0,
            loan.get("duration_months") or 1
        )
        cursor.execute("""
            UPDATE business_loans SET loan_status='Active', amount_disbursed=%s,
                disbursement_date=%s, first_payment_date=%s, next_payment_date=%s,
                payment_method=%s, transaction_reference=%s,
                principal_outstanding=%s, interest_outstanding=%s, total_outstanding=%s,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=%s AND user_id=%s
        """, (
            amount, disbursement_date, first_payment_date, first_payment_date,
            request.form.get("payment_method", "").strip(),
            request.form.get("transaction_reference", "").strip(),
            principal, float(loan.get("total_interest") or 0),
            principal + float(loan.get("total_interest") or 0), loan_id, user_id
        ))
        db.commit()
        flash("Loan disbursed successfully.", "success")
    except ValueError as exc:
        if db:
            db.rollback()
        flash(str(exc), "error")
    except Exception as exc:
        if db:
            db.rollback()
        app.logger.exception("DISBURSE LOAN ERROR: %s", exc)
        flash("Could not disburse this loan.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    return redirect(url_for("items") + "#loanManagementTab")


@app.route("/business-loans/repayments/add", methods=["POST"])


# 49. LOAN MANAGEMENT — RECORD REPAYMENTS AND PAYMENT STATUS

def add_business_loan_repayment():
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]
    db = None
    cursor = None
    try:
        loan_id = int(request.form.get("loan_id", "0"))
        payment_date = _loan_date(request.form.get("payment_date"), date.today())
        amount_received = round(float(request.form.get("amount_received", "0") or 0), 2)
        principal_paid = round(float(request.form.get("principal_paid", "0") or 0), 2)
        interest_paid = round(float(request.form.get("interest_paid", "0") or 0), 2)
        penalty_paid = round(float(request.form.get("penalty_paid", "0") or 0), 2)
        if amount_received <= 0 or min(principal_paid, interest_paid, penalty_paid) < 0:
            raise ValueError("Enter valid repayment amounts.")
        if round(principal_paid + interest_paid + penalty_paid, 2) != amount_received:
            raise ValueError("Principal, interest and penalty portions must add up to the amount received.")
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        ensure_loan_tables(cursor)
        cursor.execute("SELECT * FROM business_loans WHERE id=%s AND user_id=%s FOR UPDATE", (loan_id, user_id))
        loan = cursor.fetchone()
        if not loan:
            raise ValueError("Select a valid loan belonging to your business.")
        if loan.get("loan_status") not in ("Active", "Overdue"):
            raise ValueError("Repayments can only be recorded against an active loan.")
        principal_left = round(float(loan.get("principal_outstanding") or 0), 2)
        interest_left = round(float(loan.get("interest_outstanding") or 0), 2)
        if principal_paid > principal_left or interest_paid > interest_left:
            raise ValueError("The repayment allocation cannot exceed the outstanding principal or interest.")
        cursor.execute("""
            INSERT INTO business_loan_repayments (
                loan_id, user_id, payment_date, amount_received, amount_paid,
                principal_paid, interest_paid, penalty_paid, payment_method,
                transaction_reference, notes
            ) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
        """, (
            loan_id, user_id, payment_date, amount_received, amount_received,
            principal_paid, interest_paid, penalty_paid,
            request.form.get("payment_method", "").strip(),
            request.form.get("transaction_reference", "").strip(),
            request.form.get("notes", "").strip()
        ))
        new_principal = max(0, round(principal_left - principal_paid, 2))
        new_interest = max(0, round(interest_left - interest_paid, 2))
        new_total = round(new_principal + new_interest, 2)
        new_status = "Completed" if new_total <= 0 else "Active"
        next_date = None if new_total <= 0 else (
            loan.get("first_payment_date") or loan.get("next_payment_date")
            if (loan.get("repayment_frequency") or "").lower() == "once-off"
            else _loan_due_date(payment_date, loan.get("repayment_frequency"))
        )
        cursor.execute("""
            UPDATE business_loans SET
                amount_repaid=COALESCE(amount_repaid,0)+%s,
                principal_recovered=COALESCE(principal_recovered,0)+%s,
                interest_collected=COALESCE(interest_collected,0)+%s,
                penalty_collected=COALESCE(penalty_collected,0)+%s,
                principal_outstanding=%s, interest_outstanding=%s,
                total_outstanding=%s, loan_status=%s, next_payment_date=%s,
                updated_at=CURRENT_TIMESTAMP
            WHERE id=%s AND user_id=%s
        """, (
            amount_received, principal_paid, interest_paid, penalty_paid,
            new_principal, new_interest, new_total, new_status, next_date,
            loan_id, user_id
        ))
        db.commit()
        flash("Repayment recorded successfully. Interest collected is tracked separately.", "success")
    except (ValueError, TypeError) as exc:
        if db:
            db.rollback()
        flash(str(exc) or "Enter valid repayment details.", "error")
    except Exception as exc:
        if db:
            db.rollback()
        app.logger.exception("ADD LOAN REPAYMENT ERROR: %s", exc)
        flash("Could not record the repayment.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    return redirect(url_for("items") + "#loanManagementTab")




@app.route("/business-loans/<int:loan_id>/payment-status", methods=["POST"])
def update_business_loan_payment_status(loan_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    user_id = session["user_id"]
    selected_status = (request.form.get("payment_status") or "").strip().lower()
    if selected_status not in {"paid", "not_paid"}:
        flash("Choose Paid or Not paid.", "error")
        return redirect(url_for("items") + "#loanManagementTab")

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        ensure_loan_tables(cursor)
        cursor.execute("SELECT * FROM business_loans WHERE id=%s AND user_id=%s FOR UPDATE", (loan_id, user_id))
        loan = cursor.fetchone()
        if not loan:
            raise ValueError("Loan not found in this business account.")

        if selected_status == "paid":
            principal_left = round(float(loan.get("principal_outstanding") or 0), 2)
            interest_left = round(float(loan.get("interest_outstanding") or 0), 2)
            total_left = round(principal_left + interest_left, 2)
            if total_left <= 0:
                cursor.execute("UPDATE business_loans SET loan_status='Completed' WHERE id=%s AND user_id=%s", (loan_id, user_id))
                flash("This loan is already fully paid.", "success")
            else:
                cursor.execute("""
                    INSERT INTO business_loan_repayments
                    (loan_id,user_id,payment_date,amount_received,amount_paid,principal_paid,interest_paid,penalty_paid,notes)
                    VALUES (%s,%s,%s,%s,%s,%s,%s,0,%s)
                """, (loan_id, user_id, date.today(), total_left, total_left,
                      principal_left, interest_left, "Full outstanding balance marked as received by account user."))
                cursor.execute("""
                    UPDATE business_loans SET
                        amount_repaid=COALESCE(amount_repaid,0)+%s,
                        principal_recovered=COALESCE(principal_recovered,0)+%s,
                        interest_collected=COALESCE(interest_collected,0)+%s,
                        principal_outstanding=0, interest_outstanding=0, total_outstanding=0,
                        loan_status='Completed', next_payment_date=NULL, updated_at=CURRENT_TIMESTAMP
                    WHERE id=%s AND user_id=%s
                """, (total_left, principal_left, interest_left, loan_id, user_id))
                flash("Loan marked Paid. The remaining principal and interest were recorded as a repayment.", "success")
        else:
            if float(loan.get("total_outstanding") or 0) <= 0:
                raise ValueError("A fully paid loan cannot be changed back to Not paid. Create a new loan record if this was recorded by mistake.")
            due = loan.get("next_payment_date")
            new_status = "Overdue" if due and due < date.today() else "Active"
            cursor.execute("UPDATE business_loans SET loan_status=%s, updated_at=CURRENT_TIMESTAMP WHERE id=%s AND user_id=%s",
                           (new_status, loan_id, user_id))
            flash("Loan remains unpaid. Its outstanding balance has been kept unchanged.", "success")
        db.commit()
    except ValueError as exc:
        if db:
            db.rollback()
        flash(str(exc), "error")
    except Exception as exc:
        if db:
            db.rollback()
        app.logger.exception("UPDATE LOAN PAYMENT STATUS ERROR: %s", exc)
        flash("Could not update this loan's payment status.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()
    return redirect(url_for("items") + "#loanManagementTab")










@app.route(
    "/items/add",
    methods=["POST"]
)


# 50. ITEMS / INVENTORY — ADD ITEM

def add_item():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    item_name = request.form.get(
        "item_name",
        ""
    ).strip()

    sku = request.form.get(
        "sku",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    item_type = request.form.get(
        "item_type",
        "Product"
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    supplier = request.form.get(
        "supplier",
        ""
    ).strip()

    quantity = request.form.get(
        "quantity",
        "0"
    ).strip()

    low_stock_level = request.form.get(
        "low_stock_level",
        "5"
    ).strip()

    cost_price = request.form.get(
        "cost_price",
        "0"
    ).strip()

    selling_price = request.form.get(
        "selling_price",
        "0"
    ).strip()

    status = request.form.get(
        "status",
        "Active"
    ).strip()

    if not item_name:

        flash(
            "Item name is required.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    try:

        quantity = float(
            quantity or 0
        )

        low_stock_level = float(
            low_stock_level or 5
        )

        cost_price = float(
            cost_price or 0
        )

        selling_price = float(
            selling_price or 0
        )

    except ValueError:

        flash(
            "Please enter valid numbers.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            INSERT INTO inventory
            (
                user_id,
                item_name,
                sku,
                category,
                item_type,
                description,
                supplier,
                quantity,
                low_stock_level,
                cost_price,
                selling_price,
                status
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            """,
            (
                user_id,
                item_name,
                sku,
                category,
                item_type,
                description,
                supplier,
                quantity,
                low_stock_level,
                cost_price,
                selling_price,
                status
            )
        )

        db.commit()

        flash(
            f"{item_type} added successfully!",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "ADD INVENTORY ERROR:",
            e
        )

        flash(
            "Could not add inventory item.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )











@app.route(
    "/items/edit/<int:item_id>",
    methods=["POST"]
)


# 51. ITEMS / INVENTORY — EDIT ITEM

def edit_item(item_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    item_name = request.form.get(
        "item_name",
        ""
    ).strip()

    sku = request.form.get(
        "sku",
        ""
    ).strip()

    category = request.form.get(
        "category",
        ""
    ).strip()

    item_type = request.form.get(
        "item_type",
        "Product"
    ).strip()

    description = request.form.get(
        "description",
        ""
    ).strip()

    supplier = request.form.get(
        "supplier",
        ""
    ).strip()

    status = request.form.get(
        "status",
        "Active"
    ).strip()

    try:

        quantity = float(
            request.form.get(
                "quantity",
                0
            )
        )

        low_stock_level = float(
            request.form.get(
                "low_stock_level",
                5
            )
        )

        cost_price = float(
            request.form.get(
                "cost_price",
                0
            )
        )

        selling_price = float(
            request.form.get(
                "selling_price",
                0
            )
        )

    except ValueError:

        flash(
            "Please enter valid numbers.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    if not item_name:

        flash(
            "Item name is required.",
            "error"
        )

        return redirect(
            url_for("items")
        )

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            UPDATE inventory

            SET

                item_name = %s,

                sku = %s,

                category = %s,

                item_type = %s,

                description = %s,

                supplier = %s,

                quantity = %s,

                low_stock_level = %s,

                cost_price = %s,

                selling_price = %s,

                status = %s

            WHERE id = %s

            AND user_id = %s
            """,
            (
                item_name,
                sku,
                category,
                item_type,
                description,
                supplier,
                quantity,
                low_stock_level,
                cost_price,
                selling_price,
                status,
                item_id,
                user_id
            )
        )

        db.commit()

        flash(
            "Inventory item updated successfully!",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "EDIT INVENTORY ERROR:",
            e
        )

        flash(
            "Could not update inventory item.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )











@app.route(
    "/items/delete/<int:item_id>",
    methods=["POST"]
)


# 52. ITEMS / INVENTORY — DELETE ITEM

def delete_item(item_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()

        cursor.execute(
            """
            DELETE FROM inventory

            WHERE id = %s

            AND user_id = %s
            """,
            (
                item_id,
                user_id
            )
        )

        db.commit()

        flash(
            "Inventory item deleted successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE INVENTORY ERROR:",
            e
        )

        flash(
            "Could not delete inventory item.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(
        url_for("items")
    )

















@app.route("/security", methods=["GET"])

# ACCOUNT SECURITY PAGE

def security():
    if "user_id" not in session:
        return redirect(url_for("login"))

    # A session-bound token protects the password-change form against cross-site submissions.
    if not session.get("security_csrf_token"):
        session["security_csrf_token"] = secrets.token_urlsafe(32)

    return render_template(
        "security.html",
        security_csrf_token=session["security_csrf_token"],
        security_user_name=session.get("user_name", "Account user"),
        security_user_email=session.get("user_email", ""),
    )


@app.route("/security/change-password", methods=["POST"])

def security_change_password():
    if "user_id" not in session:
        return redirect(url_for("login"))

    submitted_token = request.form.get("csrf_token", "")
    expected_token = session.get("security_csrf_token", "")
    if not submitted_token or not expected_token or not hmac.compare_digest(
        submitted_token, expected_token
    ):
        flash("Your security form expired. Please try again.", "error")
        session.pop("security_csrf_token", None)
        return redirect(url_for("security"))

    current_password = request.form.get("current_password", "")
    new_password = request.form.get("new_password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not current_password or not new_password or not confirm_password:
        flash("Please complete all password fields.", "error")
        return redirect(url_for("security"))

    if len(new_password) < 8:
        flash("Your new password must contain at least 8 characters.", "error")
        return redirect(url_for("security"))

    if len(new_password) > 128:
        flash("Your new password must not exceed 128 characters.", "error")
        return redirect(url_for("security"))

    if new_password != confirm_password:
        flash("The new password and confirmation do not match.", "error")
        return redirect(url_for("security"))

    if current_password == new_password:
        flash("Choose a new password that is different from your current password.", "error")
        return redirect(url_for("security"))

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute(
            "SELECT password_hash FROM users WHERE id = %s LIMIT 1",
            (session["user_id"],),
        )
        user = cursor.fetchone()

        if not user or not user.get("password_hash"):
            flash("We could not verify your account. Please log in again.", "error")
            session.clear()
            return redirect(url_for("login"))

        if not check_password_hash(user["password_hash"], current_password):
            flash("Your current password is incorrect.", "error")
            return redirect(url_for("security"))

        new_password_hash = generate_password_hash(new_password)
        cursor.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (new_password_hash, session["user_id"]),
        )
        if cursor.rowcount != 1:
            db.rollback()
            flash("Your password could not be updated. Please try again.", "error")
            return redirect(url_for("security"))

        db.commit()
        # Rotate the form token after a successful password change.
        session["security_csrf_token"] = secrets.token_urlsafe(32)
        flash("Your password has been changed successfully.", "success")
        return redirect(url_for("security"))

    except Exception:
        if db:
            try:
                db.rollback()
            except Exception:
                pass
        app.logger.exception("SECURITY PASSWORD CHANGE ERROR")
        flash("We could not change your password right now. Please try again.", "error")
        return redirect(url_for("security"))

    finally:
        if cursor:
            try:
                cursor.close()
            except Exception:
                pass
        if db:
            try:
                db.close()
            except Exception:
                pass


@app.route(
    "/settings",
    methods=["GET", "POST"]
)


# 53. SETTINGS AND COMPANY PREFERENCES

def settings():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    try:

        
        
        

        if request.method == "POST":

            

            company_name = request.form.get(
                "company_name",
                ""
            ).strip()

            industry = request.form.get(
                "industry",
                ""
            ).strip()

            specialization = request.form.get(
                "specialization",
                ""
            ).strip()

            description = request.form.get(
                "description",
                ""
            ).strip()

            

            phone = request.form.get(
                "phone",
                ""
            ).strip()

            email = request.form.get(
                "email",
                ""
            ).strip()

            website = request.form.get(
                "website",
                ""
            ).strip()

            

            address = request.form.get(
                "address",
                ""
            ).strip()

            city = request.form.get(
                "city",
                ""
            ).strip()

            country = request.form.get(
                "country",
                ""
            ).strip()

            

            services = request.form.get(
                "services",
                ""
            ).strip()

            

            bank_name = request.form.get(
                "bank_name",
                ""
            ).strip()

            account_name = request.form.get(
                "account_name",
                ""
            ).strip()

            account_number = request.form.get(
                "account_number",
                ""
            ).strip()

            branch_code = request.form.get(
                "branch_code",
                ""
            ).strip()

            payment_terms = request.form.get(
                "payment_terms",
                ""
            ).strip()

            

            logo = request.files.get(
                "logo"
            )

            logo_url = None

            if logo and logo.filename:

                if not allowed_file(
                    logo.filename
                ):

                    flash(
                        "Invalid logo format. Please use PNG, JPG or JPEG.",
                        "error"
                    )

                    return redirect(
                        url_for("settings")
                    )

                
                
                try:
                    upload_result = cloudinary.uploader.upload(
                        logo,
                        folder="altair_business_suite/company_logos",
                        public_id=f"company_{user_id}",
                        overwrite=True,
                        resource_type="image"
                    )

                    logo_url = upload_result.get("secure_url")

                    if not logo_url:
                        raise RuntimeError(
                            "Cloudinary did not return a secure logo URL."
                        )

                    app.logger.info(
                        "Company logo uploaded to Cloudinary for user_id=%s",
                        user_id
                    )

                except Exception as upload_error:
                    app.logger.exception(
                        "SETTINGS CLOUDINARY LOGO UPLOAD ERROR: %s",
                        upload_error
                    )

                    flash(
                        "Could not upload the company logo. Please check "
                        "your Cloudinary environment variables and try again.",
                        "error"
                    )

                    return redirect(url_for("settings"))

            
            
            

            cursor.execute(
                """
                SELECT id, logo

                FROM companies

                WHERE user_id = %s

                LIMIT 1
                """,
                (user_id,)
            )

            existing_company = cursor.fetchone()

            
            
            

            if existing_company:

                if logo_url:

                    cursor.execute(
                        """
                        UPDATE companies

                        SET

                            company_name = %s,

                            industry = %s,

                            specialization = %s,

                            description = %s,

                            phone = %s,

                            email = %s,

                            website = %s,

                            address = %s,

                            city = %s,

                            country = %s,

                            services = %s,

                            bank_name = %s,

                            account_name = %s,

                            account_number = %s,

                            branch_code = %s,

                            payment_terms = %s,

                            logo = %s

                        WHERE user_id = %s
                        """,
                        (
                            company_name,
                            industry,
                            specialization,
                            description,
                            phone,
                            email,
                            website,
                            address,
                            city,
                            country,
                            services,
                            bank_name,
                            account_name,
                            account_number,
                            branch_code,
                            payment_terms,
                            logo_url,
                            user_id
                        )
                    )

                else:

                    cursor.execute(
                        """
                        UPDATE companies

                        SET

                            company_name = %s,

                            industry = %s,

                            specialization = %s,

                            description = %s,

                            phone = %s,

                            email = %s,

                            website = %s,

                            address = %s,

                            city = %s,

                            country = %s,

                            services = %s,

                            bank_name = %s,

                            account_name = %s,

                            account_number = %s,

                            branch_code = %s,

                            payment_terms = %s

                        WHERE user_id = %s
                        """,
                        (
                            company_name,
                            industry,
                            specialization,
                            description,
                            phone,
                            email,
                            website,
                            address,
                            city,
                            country,
                            services,
                            bank_name,
                            account_name,
                            account_number,
                            branch_code,
                            payment_terms,
                            user_id
                        )
                    )

            
            
            

            else:

                cursor.execute(
                    """
                    INSERT INTO companies
                    (
                        user_id,

                        company_name,

                        industry,

                        specialization,

                        description,

                        phone,

                        email,

                        website,

                        address,

                        city,

                        country,

                        services,

                        bank_name,

                        account_name,

                        account_number,

                        branch_code,

                        payment_terms,

                        logo
                    )

                    VALUES
                    (
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s,
                        %s
                    )
                    """,
                    (
                        user_id,

                        company_name,

                        industry,

                        specialization,

                        description,

                        phone,

                        email,

                        website,

                        address,

                        city,

                        country,

                        services,

                        bank_name,

                        account_name,

                        account_number,

                        branch_code,

                        payment_terms,

                        logo_url
                    )
                )

            db.commit()

            flash(
                "Settings updated successfully!",
                "success"
            )

            return redirect(
                url_for("settings")
            )

        
        
        

        cursor.execute(
            """
            SELECT *

            FROM companies

            WHERE user_id = %s

            LIMIT 1
            """,
            (user_id,)
        )

        company = cursor.fetchone()

        
        
        

        if company is None:

            company = {

                "company_name": "",

                "industry": "",

                "specialization": "",

                "description": "",

                "phone": "",

                "email": "",

                "website": "",

                "address": "",

                "city": "",

                "country": "",

                "services": "",

                "bank_name": "",

                "account_name": "",

                "account_number": "",

                "branch_code": "",

                "payment_terms": "",

                "logo": None
            }

        return render_template(

            "settings.html",

            company=company,

            user_name=session.get(
                "user_name"
            ),

            user_email=session.get(
                "user_email"
            )
        )

    except Exception as e:

        db.rollback()

        print(
            "SETTINGS ERROR:",
            e
        )

        flash(
            "Could not load or save settings.",
            "error"
        )

        return redirect(
            url_for("dashboard")
        )

    finally:

        cursor.close()

        db.close()







@app.route("/ai-leads")


# 54. AI LEAD FINDER — LEAD DASHBOARD

def ai_leads():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute("""
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
        """, (user_id,))

        company = cursor.fetchone()

        
        
        

        cursor.execute("""
            SELECT *
            FROM leads
            WHERE user_id = %s
            ORDER BY id DESC
        """, (user_id,))

        leads = cursor.fetchall()

        
        
        

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leads
            WHERE user_id = %s
        """, (user_id,))

        total_leads = cursor.fetchone()["total"]

        
        
        

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leads
            WHERE user_id = %s
            AND lead_status = 'New'
        """, (user_id,))

        new_leads = cursor.fetchone()["total"]

        
        
        

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leads
            WHERE user_id = %s
            AND lead_status = 'Contacted'
        """, (user_id,))

        contacted_leads = cursor.fetchone()["total"]

        
        
        

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leads
            WHERE user_id = %s
            AND lead_status = 'Interested'
        """, (user_id,))

        interested_leads = cursor.fetchone()["total"]

        
        
        

        cursor.execute("""
            SELECT COUNT(*) AS total
            FROM leads
            WHERE user_id = %s
            AND lead_status = 'Converted'
        """, (user_id,))

        converted_leads = cursor.fetchone()["total"]

        
        
        

        return render_template(
            "index.html",
            active_view="ai_leads",
            company=company,
            leads=leads,
            total_leads=total_leads,
            new_leads=new_leads,
            contacted_leads=contacted_leads,
            interested_leads=interested_leads,
            converted_leads=converted_leads,
            user_name=session.get("user_name", ""),
            user_email=session.get("user_email", "")
        )

    except Exception as e:

        print("AI LEADS ERROR:", e)

        flash(
            "Unable to load AI Lead Finder.",
            "error"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()
            








@app.route(
    "/ai-leads/add",
    methods=["POST"]
)


# 55. AI LEAD FINDER — ADD / UPDATE / DELETE LEADS

def add_ai_lead():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    company_name = request.form.get(
        "company_name",
        ""
    ).strip()

    industry = request.form.get(
        "industry",
        ""
    ).strip()

    location = request.form.get(
        "location",
        ""
    ).strip()

    website = request.form.get(
        "website",
        ""
    ).strip()

    email = request.form.get(
        "email",
        ""
    ).strip()

    phone = request.form.get(
        "phone",
        ""
    ).strip()

    contact_person = request.form.get(
        "contact_person",
        ""
    ).strip()

    source = request.form.get(
        "source",
        "Manual"
    ).strip()

    notes = request.form.get(
        "notes",
        ""
    ).strip()


    
    
    

    if not company_name:

        flash(
            "Company name is required.",
            "error"
        )

        return redirect(
            url_for("ai_leads")
        )


    db = None
    cursor = None

    try:

        db = get_db_connection()

        cursor = db.cursor()


        
        
        

        cursor.execute(
            """
            INSERT INTO leads
            (
                user_id,
                company_name,
                industry,
                location,
                website,
                email,
                phone,
                contact_person,
                source,
                lead_status,
                lead_score,
                ai_analysis,
                ai_reason,
                ai_message,
                notes
            )

            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'New',
                0,
                '',
                '',
                '',
                %s
            )
            """,
            (
                user_id,
                company_name,
                industry,
                location,
                website,
                email,
                phone,
                contact_person,
                source,
                notes
            )
        )


        db.commit()


        flash(
            "Lead added successfully!",
            "success"
        )


    except Exception as e:

        if db:
            db.rollback()

        print(
            "ADD AI LEAD ERROR:",
            e
        )

        flash(
            "Could not add lead.",
            "error"
        )


    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()


    return redirect(
        url_for("ai_leads")
    )









@app.route(
    "/ai-leads/<int:lead_id>/status",
    methods=["POST"]
)
def update_lead_status(lead_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute("""
            SELECT *
            FROM companies
            WHERE user_id = %s
            LIMIT 1
        """, (user_id,))

        company = cursor.fetchone()

        
        
        

        cursor.execute("""
            SELECT *
            FROM leads
            WHERE user_id = %s
            ORDER BY id DESC
        """, (user_id,))

        leads = cursor.fetchall()

        
        
        

        cursor.execute("""
            SELECT
                COUNT(*) AS total_leads,

                COALESCE(
                    SUM(
                        CASE
                            WHEN lead_status = 'New'
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS new_leads,

                COALESCE(
                    SUM(
                        CASE
                            WHEN lead_status = 'Contacted'
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS contacted_leads,

                COALESCE(
                    SUM(
                        CASE
                            WHEN lead_status = 'Interested'
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS interested_leads,

                COALESCE(
                    SUM(
                        CASE
                            WHEN lead_status = 'Converted'
                            THEN 1
                            ELSE 0
                        END
                    ), 0
                ) AS converted_leads

            FROM leads
            WHERE user_id = %s
        """, (user_id,))

        stats = cursor.fetchone()

        return render_template(
            "index.html",
            active_view="ai_leads",
            company=company,
            leads=leads,
            total_leads=stats["total_leads"],
            new_leads=stats["new_leads"],
            contacted_leads=stats["contacted_leads"],
            interested_leads=stats["interested_leads"],
            converted_leads=stats["converted_leads"],
            user_name=session.get("user_name"),
            user_email=session.get("user_email")
        )

    except Exception as e:

        print("AI LEADS ERROR:", e)

        flash(
            "Unable to load AI Lead Finder.",
            "error"
        )

        return redirect(url_for("dashboard"))

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()


@app.route("/ai-leads/<int:lead_id>/edit", methods=["POST"])
def edit_ai_lead(lead_id):

    
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    
    company_name = request.form.get("company_name", "").strip()
    industry = request.form.get("industry", "").strip()
    location = request.form.get("location", "").strip()
    contact_person = request.form.get("contact_person", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    website = request.form.get("website", "").strip()
    source = request.form.get("source", "Manual").strip()
    lead_status = request.form.get("lead_status", "New").strip()
    ai_analysis = request.form.get("ai_analysis", "").strip()
    ai_reason = request.form.get("ai_reason", "").strip()
    ai_message = request.form.get("ai_message", "").strip()
    notes = request.form.get("notes", "").strip()
    google_place_id = request.form.get("google_place_id", "").strip()

    
    if not company_name:
        flash("Company name is required.", "error")
        return redirect(url_for("ai_leads"))

    
    try:
        score_text = request.form.get("lead_score", "0").strip()
        lead_score = int(score_text or 0)

        if not 0 <= lead_score <= 100:
            raise ValueError

    except ValueError:
        flash("Lead score must be between 0 and 100.", "error")
        return redirect(url_for("ai_leads"))

    conn = None
    cursor = None

    try:
        conn = get_db_connection()
        cursor = conn.cursor()

        
        
        cursor.execute(
            """
            SELECT id
            FROM leads
            WHERE id = %s AND user_id = %s
            """,
            (lead_id, user_id)
        )

        if not cursor.fetchone():
            flash("Lead not found or you do not have permission to edit it.", "error")
            return redirect(url_for("ai_leads"))

        
        cursor.execute(
            """
            UPDATE leads
            SET
                company_name = %s,
                industry = %s,
                location = %s,
                contact_person = %s,
                email = %s,
                phone = %s,
                website = %s,
                source = %s,
                lead_status = %s,
                lead_score = %s,
                ai_analysis = %s,
                ai_reason = %s,
                ai_message = %s,
                notes = %s,
                google_place_id = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s AND user_id = %s
            """,
            (
                company_name,
                industry,
                location,
                contact_person,
                email,
                phone,
                website,
                source,
                lead_status,
                lead_score,
                ai_analysis,
                ai_reason,
                ai_message,
                notes,
                google_place_id,
                lead_id,
                user_id
            )
        )

        conn.commit()

        flash("Lead updated successfully!", "success")

    except Exception as e:
        if conn:
            conn.rollback()

        print("EDIT AI LEAD ERROR:", e)

        flash("Could not update the lead. Check the server logs.", "error")

    finally:
        if cursor:
            cursor.close()

        if conn:
            conn.close()

    return redirect(url_for("ai_leads"))


    
@app.route(
    "/ai-leads/<int:lead_id>/delete",
    methods=["POST"]
)
def delete_ai_lead(lead_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    db = None
    cursor = None

    try:

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute("""
            DELETE FROM leads

            WHERE id = %s
            AND user_id = %s
        """, (
            lead_id,
            user_id
        ))

        db.commit()

        flash(
            "Lead deleted successfully.",
            "success"
        )

    except Exception as e:

        if db:
            db.rollback()

        print(
            "DELETE LEAD ERROR:",
            e
        )

        flash(
            "Unable to delete lead.",
            "error"
        )

    finally:

        if cursor:
            cursor.close()

        if db:
            db.close()

    return redirect(url_for("ai_leads"))







@app.route(
    "/ai-leads/search",
    methods=["POST"]
)


# 56. AI LEAD FINDER — SEARCH FOR POTENTIAL CUSTOMERS

def search_ai_leads():

    
    
    

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    user_id = session["user_id"]


    
    
    

    services = request.form.get(
        "services",
        ""
    ).strip()

    location = request.form.get(
        "location",
        ""
    ).strip()

    industry = request.form.get(
        "industry",
        ""
    ).strip()

    business_size = request.form.get(
        "business_size",
        ""
    ).strip()

    keywords = request.form.get(
        "keywords",
        ""
    ).strip()

    prospect_type = request.form.get("prospect_type", "businesses").strip().lower()
    if prospect_type not in {"businesses", "people", "both"}:
        prospect_type = "businesses"


    
    
    

    try:

        max_results = int(
            request.form.get(
                "max_results",
                10
            )
        )

    except (
        ValueError,
        TypeError
    ):

        max_results = 10


    
    
    max_results = max(1, min(max_results, 20))


    
    
    

    if not services:

        flash(
            "Please enter the service or product you offer.",
            "error"
        )

        return redirect(
            url_for("ai_leads")
        )


    if not location:

        flash(
            "Please enter the target location.",
            "error"
        )

        return redirect(
            url_for("ai_leads")
        )


    
    
    
    
    source_errors = []
    discovered_places = []
    seen_source_ids = set()

    audience_terms = []
    if industry and industry.lower() not in {"any", "all", "all industries"}:
        audience_terms.append(industry)
    if keywords:
        audience_terms.append(keywords)
    if business_size and business_size.lower() not in {"any", "any business size"}:
        audience_terms.append(business_size + " business")
    audience_terms.append(location)
    audience_query = " ".join(part for part in audience_terms if part).strip() or location
    
    
    
    search_query = audience_query

    print("=" * 70)
    print("ALTAIR MULTI-SOURCE LEAD SEARCH")
    print("Audience query:", audience_query)
    print("Offer to qualify against:", services)
    print("Prospect mode:", prospect_type)
    print("=" * 70)

    
    
    google_api_key = os.environ.get("GOOGLE_PLACES_API_KEY", "").strip()
    if google_api_key:
        google_query = " ".join(part for part in [audience_query, "businesses"] if part).strip()
        try:
            response = requests.post(
                "https://places.googleapis.com/v1/places:searchText",
                headers={
                    "Content-Type": "application/json",
                    "X-Goog-Api-Key": google_api_key,
                    "X-Goog-FieldMask": (
                        "places.id,places.displayName,places.formattedAddress,"
                        "places.websiteUri,places.nationalPhoneNumber,"
                        "places.internationalPhoneNumber,places.types,"
                        "places.businessStatus,places.googleMapsUri,places.primaryType"
                    ),
                },
                json={
                    "textQuery": google_query,
                    "pageSize": min(max_results, 20),
                    "languageCode": "en",
                },
                timeout=25,
            )
            print("GOOGLE PLACES SEARCH STATUS:", response.status_code, "QUERY:", google_query)
            if response.status_code == 200:
                payload = response.json() if response.content else {}
                for place in payload.get("places", []) or []:
                    place_id = str(place.get("id") or "").strip()
                    if not place_id or place_id in seen_source_ids:
                        continue
                    seen_source_ids.add(place_id)
                    normalized = dict(place)
                    normalized["id"] = place_id
                    normalized["_source_type"] = "Google Places"
                    normalized["_prospect_type"] = "Business / Organization"
                    normalized["_email_from_snippet"] = ""
                    normalized["_evidence_text"] = ""
                    discovered_places.append(normalized)
                    if len([x for x in discovered_places if x.get("_source_type") == "Google Places"]) >= max_results:
                        break
            else:
                print("GOOGLE PLACES ERROR BODY:", response.text[:700])
                source_errors.append(f"Google Places search failed (HTTP {response.status_code}); Facebook search will still be attempted.")
        except requests.RequestException as exc:
            print("GOOGLE PLACES CONNECTION ERROR:", type(exc).__name__, str(exc))
            source_errors.append("Could not connect to Google Places; Facebook search will still be attempted.")
        except (ValueError, TypeError) as exc:
            print("GOOGLE PLACES RESPONSE ERROR:", type(exc).__name__, str(exc))
            source_errors.append("Google Places returned an unreadable response; Facebook search will still be attempted.")
    else:
        source_errors.append("GOOGLE_PLACES_API_KEY is not configured, so Google Places was skipped; Facebook discovery will still be attempted.")

    
    
    brave_api_key = os.environ.get("BRAVE_SEARCH_API_KEY", "").strip()
    facebook_pages = []
    if brave_api_key:
        search_queries = []
        query_variants = [
            f"site:facebook.com {audience_query}",
            f"site:facebook.com/pages {audience_query}",
        ]
        if industry and industry.lower() not in {"any", "all", "all industries"}:
            query_variants.append(f"site:facebook.com {industry} {location}")
        if keywords:
            query_variants.append(f"site:facebook.com {keywords} {location}")
        for query_text in query_variants:
            query_text = re.sub(r"\s+", " ", query_text).strip()
            if query_text and query_text not in search_queries:
                search_queries.append(query_text)

        seen_page_urls = set()
        for web_query in search_queries:
            if len(facebook_pages) >= max_results:
                break
            try:
                response = requests.get(
                    "https://api.search.brave.com/res/v1/web/search",
                    params={
                        "q": web_query,
                        "count": min(20, max(5, max_results * 2)),
                        "safesearch": "moderate",
                        "search_lang": "en",
                    },
                    headers={
                        "Accept": "application/json",
                        "X-Subscription-Token": brave_api_key,
                    },
                    timeout=20,
                )
                print("BRAVE FACEBOOK SEARCH STATUS:", response.status_code, "QUERY:", web_query)
                if response.status_code != 200:
                    print("BRAVE SEARCH ERROR BODY:", response.text[:700])
                    if response.status_code in (401, 403):
                        source_errors.append("Brave rejected BRAVE_SEARCH_API_KEY; Google Places results remain available.")
                    elif response.status_code == 429:
                        source_errors.append("Brave Search rate limit reached; Google Places results remain available.")
                    else:
                        source_errors.append(f"Brave Search returned HTTP {response.status_code}; Google Places results remain available.")
                    continue

                payload = response.json() if response.content else {}
                web_block = payload.get("web", {}) if isinstance(payload, dict) else {}
                for item in (web_block.get("results", []) if isinstance(web_block, dict) else []) or []:
                    page_url = str(item.get("url") or "").strip()
                    title = str(item.get("title") or "").strip()
                    description = str(item.get("description") or "").strip()
                    parsed_url = page_url.lower().split("?", 1)[0].rstrip("/")
                    if "facebook.com/" not in parsed_url:
                        continue
                    if any(part in parsed_url for part in (
                        "/groups/", "/events/", "/marketplace/", "/watch/",
                        "/reel/", "/photo", "/videos/", "/story.php", "/login/"
                    )):
                        continue
                    if not title or not page_url or parsed_url in seen_page_urls:
                        continue
                    if parsed_url in {"https://www.facebook.com", "https://facebook.com"}:
                        continue
                    seen_page_urls.add(parsed_url)
                    combined_text = f"{title} {description}"
                    phone_match = re.search(r"(?:\+?\d[\d ()().-]{6,}\d)", combined_text)
                    email_match = re.search(r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}", combined_text, re.I)
                    display_name = re.sub(r"\s*[-|:]?\s*Facebook\s*$", "", title, flags=re.I).strip() or title or "Public Facebook Page"
                    page_id = "fbweb_" + re.sub(r"[^a-zA-Z0-9]", "", parsed_url)[-80:]
                    if page_id in seen_source_ids:
                        continue
                    seen_source_ids.add(page_id)
                    facebook_pages.append({
                        "id": page_id,
                        "displayName": {"text": display_name[:255]},
                        "formattedAddress": location,
                        "websiteUri": "",
                        "nationalPhoneNumber": phone_match.group(0).strip() if phone_match else "",
                        "internationalPhoneNumber": "",
                        "types": [industry.replace(" ", "_").lower()] if industry and industry.lower() not in {"any", "all", "all industries"} else [],
                        "businessStatus": "Public Facebook Page",
                        "googleMapsUri": page_url,
                        "_prospect_type": "Business / Organization" if prospect_type != "people" else "Public Page / Potential Customer",
                        "_source_type": "Facebook public web result",
                        "_email_from_snippet": email_match.group(0) if email_match else "",
                        "_evidence_text": description,
                        "_meta_page_id": "",
                    })
                    if len(facebook_pages) >= max_results:
                        break
            except requests.RequestException as exc:
                print("BRAVE FACEBOOK SEARCH CONNECTION ERROR:", type(exc).__name__, str(exc))
                source_errors.append("Could not connect to Brave Search; Google Places results remain available.")
            except (ValueError, TypeError) as exc:
                print("BRAVE FACEBOOK SEARCH RESPONSE ERROR:", type(exc).__name__, str(exc))
                source_errors.append("Brave Search returned an unreadable response; Google Places results remain available.")
    else:
        source_errors.append("BRAVE_SEARCH_API_KEY is not configured, so Facebook discovery was skipped; Google Places can still work.")

    
    
    google_places = discovered_places + facebook_pages
    print("MULTI-SOURCE TOTALS — Google Places:", len(discovered_places), "Facebook public Pages:", len(facebook_pages))

    
    
    if discovered_places and facebook_pages:
        flash(
            f"Search completed: Google Places found {len(discovered_places)} businesses and Facebook public-page search found {len(facebook_pages)} pages.",
            "success"
        )
    elif discovered_places:
        flash(
            f"Search completed using Google Places ({len(discovered_places)} results). Facebook search returned no results or was unavailable, so Google results are shown on their own.",
            "success"
        )
    elif facebook_pages:
        flash(
            f"Google Places returned no results or was unavailable. Showing {len(facebook_pages)} publicly indexed Facebook Pages instead.",
            "success"
        )
    else:
        flash(
            "No results were returned by Google Places or Facebook public-page search. Check the API keys and try a broader industry, keyword, or location. Your other Altair features are unaffected.",
            "error"
        )

    if prospect_type in {"people", "both"}:
        flash(
            "Facebook discovery can return publicly indexed Pages only. It cannot search private personal profiles, private groups, or hidden contact details.",
            "warning"
        )
    for source_error in dict.fromkeys(source_errors):
        flash(source_error, "warning")

    
    

    
    
    
    
    place_ids = [place.get("id") for place in google_places if place.get("id")]
    existing_lead_statuses = {}

    if place_ids:
        status_db = status_cursor = None
        try:
            status_db = get_db_connection()
            status_cursor = status_db.cursor(dictionary=True)
            placeholders = ",".join(["%s"] * len(place_ids))
            status_cursor.execute(
                f"SELECT google_place_id, lead_status FROM leads "
                f"WHERE user_id = %s AND google_place_id IN ({placeholders})",
                tuple([user_id] + place_ids)
            )
            for row in status_cursor.fetchall():
                existing_lead_statuses[row.get("google_place_id")] = (row.get("lead_status") or "").lower()
        except Exception as exc:
            
            print("BATCH LEAD STATUS LOOKUP ERROR:", type(exc).__name__, str(exc))
        finally:
            if status_cursor:
                status_cursor.close()
            if status_db:
                status_db.close()

    google_results = []
    try:
        seller_profile = get_company_for_user(user_id) or {}
    except Exception as exc:
        print("LEAD OUTREACH PROFILE LOOKUP ERROR:", type(exc).__name__, str(exc))
        seller_profile = {}
    sender_name = (seller_profile.get("company_name") or session.get("user_name") or "our team").strip()

    for place in google_places:


        
        
        

        display_name = place.get(
            "displayName",
            {}
        )


        company_name = display_name.get(
            "text",
            "Unknown Business"
        )


        
        
        

        phone = (

            place.get(
                "nationalPhoneNumber"
            )

            or

            place.get(
                "internationalPhoneNumber"
            )

            or

            ""
        )


        
        
        

        types = place.get(
            "types",
            []
        )


        
        
        

        industry_name = ""


        ignored_types = {

            "point_of_interest",

            "establishment",

            "store",

            "premise",

            "political",

            "locality",

            "geocode"
        }


        for place_type in types:

            if place_type not in ignored_types:

                industry_name = (

                    place_type

                    .replace(
                        "_",
                        " "
                    )

                    .title()
                )

                break


        
        
        

        if not industry_name:

            industry_name = industry


        
        
        

        address = place.get(
            "formattedAddress",
            ""
        )


        
        
        

        website = place.get(
            "websiteUri",
            ""
        )

        
        
        business_email = place.get("_email_from_snippet") or (find_public_business_email(website) if place.get("_source_type", "Google Places") == "Google Places" else "")


        
        
        

        business_status = place.get(
            "businessStatus",
            ""
        )


        
        
        

        google_maps_url = place.get(
            "googleMapsUri",
            ""
        )


        
        
        

        potential_lead = {

            "google_place_id":
                place.get(
                    "id",
                    ""
                ),

            "company_name":
                company_name,

            "address":
                address,

            "website":
                website,

            "email":
                business_email,

            "phone":
                phone,

            "industry":
                industry_name,

            "types":
                types,

            "business_status":
                business_status,

            "google_maps_url":
                google_maps_url,

            "source_url":
                google_maps_url,

            "prospect_type": place.get("_prospect_type", "Business / Organization"),
            "source_type": place.get("_source_type", "Google Places"),
            "evidence_text": place.get("_evidence_text", ""),
            "services_offered": "",

            
            "_not_contacted_or_converted": (
                existing_lead_statuses.get(place.get("id"))
                not in ("contacted", "converted")
            ),
            "_prospect_type": place.get("_prospect_type", "Business / Organization"),
            "_source_type": place.get("_source_type", "Google Places"),
            "evidence_text": place.get("_evidence_text", ""),
            "prospect_type": place.get("_prospect_type", "Business / Organization")
        }


        
        
        

        if potential_lead.get("prospect_type") == "Business / Organization" and is_likely_competitor(potential_lead, services):

            print(
                "COMPETITOR SKIPPED:",
                company_name
            )

            continue


        
        
        

        try:
            qualification = qualify_lead_with_ai(
                lead=potential_lead,
                service=services,
                target_industry=industry,
                target_location=location,
                business_size=business_size,
                keywords=keywords,
                user_id=user_id,
                sender_name=sender_name
            ) or {}
        except Exception as exc:
            
            print("LEAD AI QUALIFICATION ERROR:", company_name, type(exc).__name__, str(exc))
            qualification = {
                "lead_score": 0,
                "ai_analysis": "AI qualification was unavailable for this result.",
                "ai_reason": "The lead was found, but the qualification step could not complete.",
                "ai_message": "",
                "lead_quality": "Needs Review",
                "score_breakdown": {}
            }


        
        
        

        potential_lead.update({

            "lead_score":
                qualification.get(
                    "lead_score",
                    0
                ),

            "ai_analysis":
                qualification.get(
                    "ai_analysis",
                    ""
                ),

            "ai_reason":
                qualification.get(
                    "ai_reason",
                    ""
                ),

            "ai_message":
                qualification.get(
                    "ai_message",
                    ""
                ),

            "lead_quality":
                qualification.get(
                    "lead_quality",
                    "Potential Lead"
                ),

            "score_breakdown":
                qualification.get(
                    "score_breakdown",
                    {}
                )
        })


        
        
        final_score = int(potential_lead.get("lead_score") or 0)
        if final_score >= 80:
            potential_lead["lead_group"] = "High-Intent Lead"
        elif final_score >= 60:
            potential_lead["lead_group"] = "Strong Opportunity"
        elif final_score >= 40:
            potential_lead["lead_group"] = "Potential Customer"
        elif final_score >= 20:
            potential_lead["lead_group"] = "Business Prospect"
        else:
            potential_lead["lead_group"] = "Needs Verification"

        
        

        google_results.append(
            potential_lead
        )


    
    
    

    google_results.sort(

        key=lambda lead:
            lead.get(
                "lead_score",
                0
            ),

        reverse=True
    )


    
    
    

    if not google_results:

        flash(
            "No suitable potential customers were found. "
            "Try changing the location, industry or keywords.",
            "error"
        )


    
    
    

    return render_template(

        "index.html",
        active_view="ai_leads",

        company=get_company_for_user(
            user_id
        ),

        leads=get_leads_for_user(
            user_id
        ),

        total_leads=get_lead_count(
            user_id
        ),

        new_leads=get_lead_status_count(
            user_id,
            "New"
        ),

        contacted_leads=get_lead_status_count(
            user_id,
            "Contacted"
        ),

        interested_leads=get_lead_status_count(
            user_id,
            "Interested"
        ),

        converted_leads=get_lead_status_count(
            user_id,
            "Converted"
        ),

        google_results=google_results,

        search_performed=True,

        search_query=search_query,

        search_services=services,

        search_location=location,

        search_industry=industry,

        search_business_size=business_size,

        search_keywords=keywords,

        search_prospect_type=prospect_type,

        search_max_results=max_results,

        user_name=session.get(
            "user_name"
        ),

        user_email=session.get(
            "user_email"
        )
    )








# 57. AI LEAD FINDER — COMPANY AND LEAD DATABASE HELPERS

def get_company_for_user(
    user_id
):

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT *
        FROM companies
        WHERE user_id = %s
        LIMIT 1
        """,
        (
            user_id,
        )
    )

    company = cursor.fetchone()

    cursor.close()

    db.close()

    return company






def get_leads_for_user(
    user_id
):

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT *
        FROM leads
        WHERE user_id = %s
        ORDER BY id DESC
        """,
        (
            user_id,
        )
    )

    leads = cursor.fetchall()

    cursor.close()

    db.close()

    return leads






def get_lead_count(
    user_id
):

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM leads
        WHERE user_id = %s
        """,
        (
            user_id,
        )
    )

    result = cursor.fetchone()

    cursor.close()

    db.close()

    return result["total"]






def get_lead_status_count(
    user_id,
    status
):

    db = get_db_connection()

    cursor = db.cursor(
        dictionary=True
    )

    cursor.execute(
        """
        SELECT COUNT(*) AS total
        FROM leads
        WHERE user_id = %s
        AND lead_status = %s
        """,
        (
            user_id,
            status
        )
    )

    result = cursor.fetchone()

    cursor.close()

    db.close()

    return result["total"]






def is_likely_competitor(lead, service):
    """Exclude only a clearly evidenced direct competitor for the chosen offer.

    A name, website, or broad industry alone is not enough to classify a lead as
    a competitor. This intentionally avoids hard-coded assumptions about web
    agencies or any one seller's service catalogue.
    """
    offer_text = " ".join(str(lead.get(key) or "") for key in (
        "services_offered", "service_description", "evidence_text", "industry"
    )).lower()
    service_text = (service or "").strip().lower()
    if not offer_text or not service_text:
        return False
    service_tokens = [token for token in re.findall(r"[a-z0-9]+", service_text) if len(token) > 3]
    if not service_tokens:
        return False
    overlap = sum(1 for token in set(service_tokens) if token in offer_text)
    return overlap >= max(1, min(2, len(set(service_tokens))))



def find_public_business_email(website_url):
    """Find an email explicitly published on a business homepage.

    This deliberately checks only one page with a short timeout so a Google
    Places search cannot block for several seconds per lead. It does not verify
    ownership or guarantee delivery.
    """
    if not website_url:
        return ""
    from urllib.parse import urlparse
    try:
        parsed = urlparse(website_url)
        if parsed.scheme not in ("http", "https") or not parsed.netloc:
            return ""
        headers = {"User-Agent": "AltairBusinessSuiteLeadResearch/1.0"}
        try:
            response = requests.get(
                website_url,
                headers=headers,
                timeout=(0.8, 1.2),
                allow_redirects=True,
                stream=True
            )
            try:
                if response.status_code >= 400:
                    return ""
                
                chunks = []
                total = 0
                for chunk in response.iter_content(chunk_size=16384, decode_unicode=True):
                    if not chunk:
                        continue
                    if isinstance(chunk, bytes):
                        chunk = chunk.decode("utf-8", errors="ignore")
                    remaining = 150000 - total
                    if remaining <= 0:
                        break
                    chunk = chunk[:remaining]
                    chunks.append(chunk)
                    total += len(chunk)
                    if total >= 150000:
                        break
                html = "".join(chunks)
                for address in re.findall(
                    r"[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}",
                    html,
                    flags=re.IGNORECASE
                ):
                    address = address.strip(".,;:()[]{}<>").lower()
                    if not address.endswith((".png", ".jpg", ".jpeg", ".webp", ".svg", ".css", ".js")):
                        return address
            finally:
                response.close()
        except requests.RequestException:
            return ""
        return ""
    except Exception as exc:
        print("PUBLIC EMAIL LOOKUP ERROR:", type(exc).__name__)
        return ""


def _lead_text_requests_service(text, service):
    'Classify actual source text; optionally use a configured Qwen-compatible endpoint.'
    raw_text = (text or "").strip()
    service = (service or "").strip()
    if not raw_text or not service:
        return 0, ""
    qwen_url = os.environ.get("QWEN_API_URL", "").strip()
    qwen_key = os.environ.get("QWEN_API_KEY", "").strip()
    qwen_model = os.environ.get("QWEN_MODEL", "qwen-plus").strip()
    if qwen_url and qwen_key:
        try:
            llm_response = requests.post(
                qwen_url,
                headers={"Authorization": f"Bearer {qwen_key}", "Content-Type": "application/json"},
                json={
                    "model": qwen_model,
                    "temperature": 0,
                    "messages": [
                        {"role": "system", "content": "Classify only the supplied text. Do not infer facts. Return JSON only with intent equal to explicit_request, vague_interest, or none, and a short evidence quote copied from the text."},
                        {"role": "user", "content": f"Service offered: {service}\nSource text: {raw_text[:4000]}\nDoes the text clearly show that the author wants to buy or hire for this service?"}
                    ]
                },
                timeout=8
            )
            llm_response.raise_for_status()
            content = llm_response.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content[content.find("{"):content.rfind("}") + 1])
            intent = str(parsed.get("intent", "none")).lower()
            quote = str(parsed.get("evidence", "")).strip()
            if quote and quote.lower() in raw_text.lower():
                if intent == "explicit_request":
                    return 25, "Configured Qwen classifier found an explicit request in source text: " + quote
                if intent == "vague_interest":
                    return 10, "Configured Qwen classifier found vague interest in source text: " + quote
            return 0, ""
        except Exception as exc:
            print("QWEN LEAD INTENT CLASSIFICATION ERROR:", exc)
            

    text = raw_text.lower()
    service = service.lower()
    website_service = any(term in service for term in (
        "website", "web development", "web design", "e-commerce", "ecommerce", "online store"
    ))
    if website_service:
        explicit_patterns = [
            r"\bi need (a |an )?(website|web site|online store|e-?commerce site)\b",
            r"\blooking for (a |an )?(website developer|web developer|someone to build|web designer)\b",
            r"\bcan anyone recommend (a |an )?(website|web|web developer|website developer)\b",
            r"\bwho can help me (build|create|develop)\b.{0,50}\b(website|web site|online store)\b",
            r"\bneed someone to (build|create|design|develop)\b.{0,50}\b(website|web site|online store)\b",
            r"\bseeking (a |an )?(web developer|website developer|web designer)\b"
        ]
        vague_patterns = [
            r"\bthinking about (getting|building|creating) (a )?(website|online store)\b",
            r"\binterested in (a )?(website|online store|web design)\b",
            r"\bwebsite (ideas|recommendations|suggestions)\b"
        ]
    else:
        words = [w for w in re.findall(r"[a-z0-9]+", service) if len(w) > 2]
        if not words or not any(word in text for word in words):
            return 0, ""
        first = re.escape(words[0])
        explicit_patterns = [
            r"\bi need\b.{0,80}\b" + first + r"\b",
            r"\blooking to hire\b.{0,80}\b" + first + r"\b",
            r"\brecommend\b.{0,80}\b" + first + r"\b"
        ]
        vague_patterns = [r"\binterested in\b.{0,80}\b" + first + r"\b"]
    if any(re.search(p, text, re.I) for p in explicit_patterns):
        return 25, "Available source text contains an explicit request matching the selected service."
    if any(re.search(p, text, re.I) for p in vague_patterns):
        return 10, "Available source text shows vague interest in the selected service."
    return 0, ""


def qualify_lead_with_ai(lead, service, target_industry, target_location, business_size, keywords, user_id=None, sender_name="our team"):
    """Evidence-based, seller-neutral lead score (0-100).

    Main score: missing public service/product details (40), buying intent (25),
    recency (10), relevance (5). Supplementary evidence is capped at 20.
    Missing website is NOT a scoring criterion.
    """
    from datetime import datetime
    prospect_name = (lead.get("company_name") or "").strip()
    website = (lead.get("website") or "").strip()
    email = (lead.get("email") or "").strip()
    phone = (lead.get("phone") or "").strip()
    industry = (lead.get("industry") or "").strip()
    address = (lead.get("address") or lead.get("location") or "").strip()
    business_status = (lead.get("business_status") or "").upper()
    source_url = (lead.get("source_url") or lead.get("google_maps_url") or "").strip()
    source_text = (lead.get("evidence_text") or lead.get("post_text") or lead.get("source_text") or "").strip()
    published_at = lead.get("published_at") or lead.get("post_published_at") or lead.get("listing_date")
    reasons, analysis_points = [], []

    
    
    service_listing = (lead.get("services_offered") or lead.get("service_description") or lead.get("offering_evidence") or "").strip()
    if not service_listing and not source_text:
        missing_service_info_points = 40
        reasons.append("The available public listing does not show a clear list or description of services/products; this is an information gap, not proof that the prospect offers none.")
        analysis_points.append("No clear services/products list was supplied by the source, so the information-gap signal earned 40 points. Website presence or absence was not used for this score.")
    elif not service_listing and source_text and not re.search(r"\b(service|services|product|products|offering|offers|speciali[sz]e|provide|provides|we do|menu|treatments|solutions)\b", source_text, re.I):
        missing_service_info_points = 40
        reasons.append("The available public text does not clearly describe services/products.")
        analysis_points.append("The public snippet does not clearly describe services/products; the website field itself does not affect this score.")
    else:
        missing_service_info_points = 0
        analysis_points.append("Public text includes service/product information, so no missing-offerings points were awarded.")

    
    intent_points, intent_reason = _lead_text_requests_service(source_text, service)
    if intent_reason:
        reasons.append(intent_reason)
    else:
        analysis_points.append("No source text demonstrating a request to buy the selected service was available; buying-intent points are zero.")

    
    recency_points = 0
    if published_at:
        try:
            published_dt = published_at if isinstance(published_at, datetime) else datetime.fromisoformat(str(published_at).replace("Z", "+00:00"))
            now = datetime.now(published_dt.tzinfo) if published_dt.tzinfo else datetime.now()
            age_hours = max(0, (now - published_dt).total_seconds() / 3600)
            if age_hours < 2: recency_points = 10
            elif age_hours < 6: recency_points = 7
            elif age_hours < 24: recency_points = 4
            elif age_hours <= 72: recency_points = 2
        except (ValueError, TypeError, OverflowError):
            analysis_points.append("The source timestamp could not be parsed; no recency points were awarded.")
    else:
        analysis_points.append("No original publication timestamp was available; no recency points were awarded.")

    
    relevance_points = 0
    service_tokens = [w for w in re.findall(r"[a-z0-9]+", (service or "").lower()) if len(w) > 3]
    target_tokens = [w for w in re.findall(r"[a-z0-9]+", " ".join([target_industry or "", keywords or ""]).lower()) if len(w) > 3]
    searchable_text = " ".join([industry, source_text, " ".join(lead.get("types") or [])]).lower()
    if any(token in searchable_text for token in service_tokens + target_tokens):
        relevance_points = 5
        analysis_points.append("Available listing text/category matches one or more of the selected service, industry, or keyword terms.")
    else:
        analysis_points.append("No direct text/category match was available for the selected search terms; no relevance points were awarded.")

    main_score = min(80, missing_service_info_points + intent_points + recency_points + relevance_points)

    
    supplementary = 0
    supplementary_reasons = []
    def award(condition, label):
        nonlocal supplementary
        if condition and supplementary < 20:
            supplementary += 1
            supplementary_reasons.append(label)

    award(bool(phone), "A public phone number is listed.")
    award(bool(email and lead.get("email_verified") is True), "Email is verified by a reliable process.")
    award(bool(address), "A location/address is available from the source.")
    target_location_l = (target_location or "").lower()
    award(bool(target_location_l and address and target_location_l in address.lower()), "Location matches the requested location text.")
    award(bool(prospect_name and prospect_name.lower() not in ("unknown business", "unknown", "public profile / request")), "A prospect/profile name is available.")
    award(bool(industry and (not target_industry or target_industry.lower() in industry.lower() or industry.lower() in target_industry.lower())), "Category is consistent with the selected target industry.")
    award(business_status == "OPERATIONAL", "The business listing is marked operational.")
    award(bool(source_url), "A public source/profile URL is available.")
    award(bool(lead.get("social_url")), "A public social profile URL is available.")
    award(bool(phone or email or website), "At least one public contact channel is listed.")
    award(bool(published_at), "The original source date is recorded.")
    award(bool(website or source_url), "A public online profile or source page is available.")
    award(bool(lead.get("visibility_issue_evidence")), "Evidence supports an online-visibility opportunity.")
    award(bool(lead.get("mobile_friendly_evidence")), "Evidence supports a mobile usability opportunity.")
    award(bool(lead.get("booking_feature_evidence")), "Evidence supports a booking opportunity.")
    award(bool(lead.get("ecommerce_feature_evidence")), "Evidence supports an e-commerce opportunity.")
    award(bool(lead.get("contact_form_evidence")), "Evidence supports an enquiry/contact opportunity.")
    award(bool(prospect_name and (phone or email or website or source_url)), "The prospect has a name and at least one supporting contact/source field.")

    if "_not_contacted_or_converted" in lead:
        not_contacted_or_converted = bool(lead.get("_not_contacted_or_converted"))
    else:
        not_contacted_or_converted = False
        if user_id and lead.get("google_place_id"):
            db = cursor = None
            try:
                db = get_db_connection()
                cursor = db.cursor(dictionary=True)
                cursor.execute("SELECT lead_status FROM leads WHERE user_id=%s AND google_place_id=%s LIMIT 1", (user_id, lead.get("google_place_id")))
                existing = cursor.fetchone()
                not_contacted_or_converted = bool(not existing or (existing.get("lead_status") or "").lower() not in ("contacted", "converted"))
            except Exception as exc:
                print("LEAD STATUS SCORE CHECK ERROR:", type(exc).__name__, str(exc))
            finally:
                if cursor: cursor.close()
                if db: db.close()
    award(not_contacted_or_converted, "Lead is not recorded as contacted or converted in this user's database.")

    supplementary = min(20, supplementary)
    score = max(0, min(100, main_score + supplementary))
    quality = ("Excellent potential lead" if score >= 80 else "Strong potential lead" if score >= 60 else "Potential lead" if score >= 40 else "Weak potential lead" if score >= 20 else "Low potential lead")
    analysis_points.append(f"Score breakdown: missing service/product information {missing_service_info_points}%, buying intent {intent_points}%, recency {recency_points}%, relevance {relevance_points}%, supplementary evidence {supplementary}%. Final lead score: {score}%.")
    ai_analysis = f"{prospect_name or 'This prospect'} was evaluated for {service or 'the selected offer'}. " + " ".join(analysis_points)
    ai_reason = " ".join(reasons) if reasons else "Score is based only on available source evidence. Verify details before outreach."
    sender_name = (sender_name or "our team").strip() or "our team"
    recipient_greeting = prospect_name or "there"
    ai_message = (
        f"Hi {recipient_greeting},\n\n"
        f"I came across your public profile/listing while researching potential contacts in {target_location or 'your area'}.\n\n"
        f"I’m reaching out from {sender_name}. We offer {service or 'services relevant to your needs'} and I wanted to ask whether this is something you may be interested in discussing.\n\n"
        "If this is not relevant, no problem at all.\n\n"
        f"Kind regards,\n{sender_name}"
    )
    return {"lead_score": score, "ai_analysis": ai_analysis, "ai_reason": ai_reason,
            "ai_message": ai_message, "lead_quality": quality,
            "score_breakdown": {"missing_service_information": missing_service_info_points, "buying_intent": intent_points,
                                "recency": recency_points, "service_relevance": relevance_points,
                                "main_score": main_score, "supplementary_score": supplementary,
                                "final_score": score, "supplementary_reasons": supplementary_reasons}}



@app.route("/save-google-lead", methods=["POST"])


# 59. AI LEAD FINDER — SAVE GOOGLE BUSINESS LEAD

def save_google_lead():

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please login first."
        }), 401

    user_id = session["user_id"]

    company_name = request.form.get("company_name", "").strip()
    industry = request.form.get("industry", "").strip()
    location = request.form.get("location", "").strip()
    website = request.form.get("website", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    google_place_id = request.form.get("google_place_id", "").strip()
    try:
        lead_score = max(0, min(100, int(request.form.get("lead_score", "0") or 0)))
    except (TypeError, ValueError):
        lead_score = 0
    ai_analysis = request.form.get("ai_analysis", "").strip()
    ai_reason = request.form.get("ai_reason", "").strip()
    ai_message = request.form.get("ai_message", "").strip()

    if not company_name:
        return jsonify({
            "success": False,
            "message": "Company name is required."
        }), 400

    try:

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        
        
        

        cursor.execute("""
            SELECT id, email
            FROM leads
            WHERE user_id = %s
            AND google_place_id = %s
            LIMIT 1
        """, (
            user_id,
            google_place_id
        ))

        existing = cursor.fetchone()

        if existing:
            
            cursor.execute("""
                UPDATE leads
                SET
                    email = CASE WHEN (email IS NULL OR email = '') AND %s <> '' THEN %s ELSE email END,
                    website = CASE WHEN (website IS NULL OR website = '') AND %s <> '' THEN %s ELSE website END,
                    phone = CASE WHEN (phone IS NULL OR phone = '') AND %s <> '' THEN %s ELSE phone END,
                    lead_score = GREATEST(COALESCE(lead_score, 0), %s)
                WHERE id = %s AND user_id = %s
            """, (email, email, website, website, phone, phone, lead_score, existing["id"], user_id))
            db.commit()
            cursor.close()
            db.close()
            return jsonify({
                "success": True,
                "already_saved": True,
                "lead_id": existing["id"],
                "message": "Lead was already saved; missing contact details were updated where available."
            })


        
        
        

        cursor.execute("""
            INSERT INTO leads
            (
                user_id,
                company_name,
                industry,
                location,
                website,
                email,
                phone,
                source,
                lead_status,
                lead_score,
                ai_analysis,
                ai_reason,
                ai_message,
                google_place_id
            )
            VALUES
            (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'Google',
                'New',
                %s,
                %s,
                %s,
                %s,
                %s
            )
        """, (
            user_id,
            company_name,
            industry,
            location,
            website,
            email,
            phone,
            lead_score,
            ai_analysis,
            ai_reason,
            ai_message,
            google_place_id
        ))

        lead_id = cursor.lastrowid

        db.commit()

        cursor.close()
        db.close()


        
        
        

        return jsonify({
            "success": True,
            "already_saved": False,
            "lead_id": lead_id,
            "message": "Lead saved successfully!",
            "lead": {
                "id": lead_id,
                "company_name": company_name,
                "industry": industry,
                "location": location,
                "email": email,
                "phone": phone,
                "website": website,
                "lead_status": "New",
                "lead_score": lead_score
            }
        })


    except Exception as e:

        print("SAVE GOOGLE LEAD ERROR:", e)

        return jsonify({
            "success": False,
            "message": "Could not save lead."
        }), 500
    

@app.route("/business-analytics", methods=["GET"])


# 60. BUSINESS ANALYTICS

def business_analytics():
    """Display analytics based on the logged-in user's own business records."""
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    
    try:
        if start_date:
            date.fromisoformat(start_date)
        if end_date:
            date.fromisoformat(end_date)
        if start_date and end_date and start_date > end_date:
            raise ValueError("Start date must be before end date")
    except ValueError:
        flash("Please choose a valid date range.", "error")
        return redirect(url_for("business_analytics"))

    db = None
    cursor = None
    company = None
    invoices = []
    expenses = []
    investments = []
    customers_count = 0
    insights = []
    error_message = None

    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)











        cursor.execute("SELECT * FROM companies WHERE user_id = %s LIMIT 1", (user_id,))
        company = cursor.fetchone()
        if not company:
            return redirect(url_for("company_setup"))

        
        cursor.execute("""
            SELECT id, invoice_number, customer_name, customer_email, item_name,
                   invoice_date, due_date, amount, status, created_at
            FROM invoices
            WHERE user_id = %s
            ORDER BY COALESCE(invoice_date, DATE(created_at)) ASC, id ASC
        """, (user_id,))
        invoices = cursor.fetchall() or []

        cursor.execute("""
            SELECT id, expense_name, category, amount, expense_date,
                   payment_method, description
            FROM expenses
            WHERE user_id = %s
            ORDER BY expense_date ASC, id ASC
        """, (user_id,))
        expenses = cursor.fetchall() or []

        cursor.execute("""
            SELECT id, investment_name, category, amount, investment_date,
                   status, description
            FROM investments
            WHERE user_id = %s
            ORDER BY investment_date ASC, id ASC
        """, (user_id,))
        investments = cursor.fetchall() or []

        cursor.execute("SELECT COUNT(*) AS total FROM customers WHERE user_id = %s", (user_id,))
        customers_count = int((cursor.fetchone() or {}).get("total") or 0)

    except Exception as exc:
        if db:
            try:
                db.rollback()
            except Exception:
                pass
        print("BUSINESS ANALYTICS ERROR:", exc)
        error_message = "Some analytics data could not be loaded. Check the Render logs and database table structure."
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    def as_iso(value):
        if not value:
            return ""
        if hasattr(value, "date") and not isinstance(value, date):
            try:
                return value.date().isoformat()
            except Exception:
                pass
        if hasattr(value, "isoformat"):
            return value.isoformat()[:10]
        return str(value)[:10]

    def within_range(value):
        day = as_iso(value)
        if not day:
            return not (start_date or end_date)
        if start_date and day < start_date:
            return False
        if end_date and day > end_date:
            return False
        return True

    invoice_rows = []
    for row in invoices:
        record_date = row.get("invoice_date") or row.get("created_at")
        if within_range(record_date):
            item = dict(row)
            item["_date"] = as_iso(record_date)
            item["_amount"] = float(row.get("amount") or 0)
            item["_status"] = str(row.get("status") or "Pending").strip().lower()
            invoice_rows.append(item)

    expense_rows = []
    for row in expenses:
        if within_range(row.get("expense_date")):
            item = dict(row)
            item["_date"] = as_iso(row.get("expense_date"))
            item["_amount"] = float(row.get("amount") or 0)
            expense_rows.append(item)

    investment_rows = []
    for row in investments:
        if within_range(row.get("investment_date")):
            item = dict(row)
            item["_date"] = as_iso(row.get("investment_date"))
            item["_amount"] = float(row.get("amount") or 0)
            investment_rows.append(item)

    paid_statuses = {"paid", "complete", "completed"}
    pending_statuses = {"pending", "unpaid", "sent", "draft"}
    overdue_statuses = {"overdue", "late"}

    total_revenue = sum(r["_amount"] for r in invoice_rows if r["_status"] in paid_statuses)
    outstanding_amount = sum(r["_amount"] for r in invoice_rows if r["_status"] in pending_statuses | overdue_statuses)
    overdue_amount = sum(r["_amount"] for r in invoice_rows if r["_status"] in overdue_statuses)
    total_expenses = sum(r["_amount"] for r in expense_rows)
    total_investments = sum(r["_amount"] for r in investment_rows)
    estimated_profit = total_revenue - total_expenses
    net_cash_flow = total_revenue - total_expenses - total_investments
    paid_invoice_count = sum(1 for r in invoice_rows if r["_status"] in paid_statuses)
    unpaid_invoice_count = sum(1 for r in invoice_rows if r["_status"] in pending_statuses | overdue_statuses)

    
    today = date.today()
    month_starts = []
    year, month = today.year, today.month
    for _ in range(5, -1, -1):
        y, m = year, month - _
        while m <= 0:
            y -= 1
            m += 12
        month_starts.append(date(y, m, 1))
    month_keys = [d.strftime("%Y-%m") for d in month_starts]
    month_labels = [d.strftime("%b %Y") for d in month_starts]
    revenue_by_month = {k: 0.0 for k in month_keys}
    expenses_by_month = {k: 0.0 for k in month_keys}
    for row in invoices:
        raw_day = row.get("invoice_date") or row.get("created_at")
        day = as_iso(raw_day)
        status = str(row.get("status") or "Pending").strip().lower()
        if day and status in paid_statuses and day[:7] in revenue_by_month:
            revenue_by_month[day[:7]] += float(row.get("amount") or 0)
    for row in expenses:
        day = as_iso(row.get("expense_date"))
        if day and day[:7] in expenses_by_month:
            expenses_by_month[day[:7]] += float(row.get("amount") or 0)

    
    top_customer_totals = {}
    for row in invoice_rows:
        if row["_status"] in paid_statuses:
            name = str(row.get("customer_name") or "Unspecified customer").strip()
            top_customer_totals[name] = top_customer_totals.get(name, 0.0) + row["_amount"]
    top_customers = [
        {"name": name, "revenue": amount}
        for name, amount in sorted(top_customer_totals.items(), key=lambda pair: pair[1], reverse=True)[:5]
    ]

    expense_categories = {}
    for row in expense_rows:
        category = str(row.get("category") or "Uncategorised")
        expense_categories[category] = expense_categories.get(category, 0.0) + row["_amount"]
    expense_breakdown = [
        {"category": name, "amount": amount}
        for name, amount in sorted(expense_categories.items(), key=lambda pair: pair[1], reverse=True)[:7]
    ]

    if total_revenue == 0 and total_expenses > 0:
        insights.append("Expenses are recorded, but no paid invoices were found in this date range. Review outstanding invoices and confirm that payments are marked Paid only after money is received.")
    elif total_revenue > 0 and estimated_profit < 0:
        insights.append("Recorded expenses are higher than revenue received in this date range. Review costs and unpaid invoices.")
    elif total_revenue > 0 and estimated_profit >= 0:
        insights.append("Your recorded revenue is covering your recorded expenses in this date range. Continue monitoring cash flow and unpaid invoices.")
    if overdue_amount > 0:
        insights.append("You have overdue invoices worth {:.2f}. Consider following up with those customers.".format(overdue_amount))
    if not insights:
        insights.append("Add invoices, expenses and customer records to start generating business insights from your actual data.")

    return render_template(
        "business_analytics.html",
        company=company,
        start_date=start_date,
        end_date=end_date,
        total_revenue=total_revenue,
        total_expenses=total_expenses,
        estimated_profit=estimated_profit,
        net_cash_flow=net_cash_flow,
        outstanding_amount=outstanding_amount,
        overdue_amount=overdue_amount,
        total_investments=total_investments,
        customers_count=customers_count,
        invoice_count=len(invoice_rows),
        paid_invoice_count=paid_invoice_count,
        unpaid_invoice_count=unpaid_invoice_count,
        top_customers=top_customers,
        expense_breakdown=expense_breakdown,
        insights=insights,
        
        chart_labels=json.dumps(month_labels),
        revenue_chart=json.dumps([round(revenue_by_month[k], 2) for k in month_keys]),
        expenses_chart=json.dumps([round(expenses_by_month[k], 2) for k in month_keys]),
        
        chart_labels_json=json.dumps(month_labels).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"),
        revenue_chart_json=json.dumps([round(revenue_by_month[k], 2) for k in month_keys]),
        expenses_chart_json=json.dumps([round(expenses_by_month[k], 2) for k in month_keys]),
        expense_labels_json=json.dumps([item["category"] for item in expense_breakdown]).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026"),
        expense_amounts_json=json.dumps([round(float(item["amount"] or 0), 2) for item in expense_breakdown]),
        error_message=error_message,
    )


















# 61. MANUAL TRANSACTIONS — DATABASE TABLE

def ensure_manual_transactions_table(cursor):
    """Create the manual ledger table if it does not already exist."""
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS manual_transactions (
            id INT AUTO_INCREMENT PRIMARY KEY,
            user_id INT NOT NULL,
            transaction_type ENUM('Income','Expense','Investment') NOT NULL,
            title VARCHAR(255) NOT NULL,
            category VARCHAR(120) DEFAULT 'General',
            amount DECIMAL(12,2) NOT NULL DEFAULT 0.00,
            transaction_date DATE NOT NULL,
            payment_method VARCHAR(100) DEFAULT 'Not specified',
            status ENUM('Completed','Pending','Cancelled') NOT NULL DEFAULT 'Completed',
            reference VARCHAR(150) DEFAULT NULL,
            notes TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            INDEX idx_manual_transactions_user_date (user_id, transaction_date),
            INDEX idx_manual_transactions_user_type (user_id, transaction_type)
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
    """)







@app.route("/transactions", methods=["GET"])


# 62. TRANSACTIONS — VIEW TRANSACTION HISTORY

def transactions():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]
    search_text = request.args.get("q", "").strip().lower()
    filter_type = request.args.get("type", "all").strip().lower()
    filter_status = request.args.get("status", "all").strip().lower()
    start_date = request.args.get("start_date", "").strip()
    end_date = request.args.get("end_date", "").strip()

    db = None
    cursor = None
    records = []
    company = None
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        ensure_manual_transactions_table(cursor)
        db.commit()

        cursor.execute("SELECT * FROM companies WHERE user_id = %s LIMIT 1", (user_id,))
        company = cursor.fetchone()

        
        cursor.execute("""
            SELECT id, transaction_type, title, category, amount,
                   transaction_date, payment_method, status, reference,
                   notes, 'Manual' AS source
            FROM manual_transactions
            WHERE user_id = %s
        """, (user_id,))
        for row in cursor.fetchall():
            d = row.get("transaction_date")
            records.append({
                "id": row["id"], "source": "Manual", "source_id": row["id"],
                "title": row.get("title") or "Transaction",
                "category": row.get("category") or "General",
                "type": row.get("transaction_type") or "Expense",
                "amount": float(row.get("amount") or 0),
                "date": d.isoformat() if d else "",
                "payment_method": row.get("payment_method") or "Not specified",
                "status": row.get("status") or "Completed",
                "reference": row.get("reference") or "",
                "notes": row.get("notes") or "",
                "can_delete": True
            })

        
        cursor.execute("""
            SELECT id, invoice_number, customer_name, item_name, invoice_date,
                   due_date, amount, status, created_at
            FROM invoices
            WHERE user_id = %s
        """, (user_id,))
        for row in cursor.fetchall():
            d = row.get("invoice_date") or row.get("created_at")
            status = str(row.get("status") or "Pending").strip().title()
            records.append({
                "id": f"invoice-{row['id']}", "source": "Invoice", "source_id": row["id"],
                "title": row.get("item_name") or ("Invoice " + str(row.get("invoice_number") or row["id"])),
                "category": "Invoice", "type": "Income",
                "amount": float(row.get("amount") or 0),
                "date": d.isoformat() if hasattr(d, "isoformat") else str(d or "")[:10],
                "payment_method": "Invoice", "status": status,
                "reference": row.get("invoice_number") or str(row["id"]),
                "notes": "Customer: " + str(row.get("customer_name") or "Not specified"),
                "can_delete": False
            })

        
        
        
        cursor.execute("""
            SELECT id, expense_name, category, amount, expense_date,
                   payment_method, description, recurring_payment_id
            FROM expenses
            WHERE user_id = %s
        """, (user_id,))
        for row in cursor.fetchall():
            d = row.get("expense_date")
            records.append({
                "id": f"expense-{row['id']}", "source": "Expense", "source_id": row["id"],
                "title": row.get("expense_name") or "Expense",
                "category": row.get("category") or "General", "type": "Expense",
                "amount": float(row.get("amount") or 0),
                "date": d.isoformat() if hasattr(d, "isoformat") else str(d or "")[:10],
                "payment_method": row.get("payment_method") or "Not specified",
                "status": "Completed", "reference": "EXP-" + str(row["id"]),
                "notes": row.get("description") or "",
                "can_delete": False
            })

    except Exception as e:
        if db:
            try: db.rollback()
            except Exception: pass
        print("TRANSACTIONS PAGE ERROR:", e)
        flash("Transactions could not be loaded. Check the database schema and Render logs.", "error")
    finally:
        if cursor:
            cursor.close()
        if db:
            db.close()

    
    
    filtered = []
    for item in records:
        item_date = (item.get("date") or "")[:10]
        item_type = str(item.get("type") or "").lower()
        item_status = str(item.get("status") or "").lower()
        if filter_type != "all" and item_type != filter_type:
            continue
        if filter_status != "all" and item_status != filter_status:
            continue
        if start_date and item_date and item_date < start_date:
            continue
        if end_date and item_date and item_date > end_date:
            continue
        haystack = " ".join(str(item.get(k) or "") for k in ("title", "category", "reference", "notes", "source", "payment_method")).lower()
        if search_text and search_text not in haystack:
            continue
        filtered.append(item)

    filtered.sort(key=lambda x: x.get("date") or "", reverse=True)

    
    total_income = sum(x["amount"] for x in records if x["type"].lower() == "income" and x["status"].lower() == "paid")
    total_income += sum(x["amount"] for x in records if x["source"] == "Manual" and x["type"].lower() == "income" and x["status"].lower() == "completed")
    total_expenses = sum(x["amount"] for x in records if x["type"].lower() in ("expense", "investment") and x["status"].lower() == "completed")
    pending_amount = sum(x["amount"] for x in records if x["status"].lower() in ("pending", "overdue"))
    net_cash_flow = total_income - total_expenses

    return render_template(
        "transactions.html", transactions=filtered, company=company,
        total_income=total_income, total_expenses=total_expenses,
        net_cash_flow=net_cash_flow, pending_amount=pending_amount,
        search_text=search_text, filter_type=filter_type,
        filter_status=filter_status, start_date=start_date, end_date=end_date
    )


@app.route("/transactions/add", methods=["POST"])


# 63. TRANSACTIONS — ADD MANUAL TRANSACTION

def add_manual_transaction():
    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]
    transaction_type = request.form.get("transaction_type", "Expense").strip().title()
    title = request.form.get("title", "").strip()
    category = request.form.get("category", "General").strip() or "General"
    amount_raw = request.form.get("amount", "").strip().replace(",", "")
    transaction_date = request.form.get("transaction_date", "").strip()
    payment_method = request.form.get("payment_method", "Not specified").strip() or "Not specified"
    status = request.form.get("status", "Completed").strip().title()
    reference = request.form.get("reference", "").strip() or None
    notes = request.form.get("notes", "").strip() or None

    if transaction_type not in ("Income", "Expense", "Investment"):
        flash("Choose a valid transaction type.", "error")
        return redirect(url_for("transactions"))
    if status not in ("Completed", "Pending", "Cancelled"):
        flash("Choose a valid transaction status.", "error")
        return redirect(url_for("transactions"))
    try:
        amount = float(amount_raw)
        if amount <= 0:
            raise ValueError
    except (TypeError, ValueError):
        flash("Enter an amount greater than zero.", "error")
        return redirect(url_for("transactions"))
    try:
        date.fromisoformat(transaction_date)
    except (TypeError, ValueError):
        flash("Choose a valid transaction date.", "error")
        return redirect(url_for("transactions"))
    if not title:
        flash("Enter a transaction name or description.", "error")
        return redirect(url_for("transactions"))

    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()
        ensure_manual_transactions_table(cursor)
        cursor.execute("""
            INSERT INTO manual_transactions
                (user_id, transaction_type, title, category, amount,
                 transaction_date, payment_method, status, reference, notes)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (user_id, transaction_type, title, category, amount,
              transaction_date, payment_method, status, reference, notes))
        db.commit()
        flash("Transaction saved successfully.", "success")
    except Exception as e:
        if db:
            db.rollback()
        print("ADD MANUAL TRANSACTION ERROR:", e)
        flash("Could not save the transaction. Please try again.", "error")
    finally:
        if cursor: cursor.close()
        if db: db.close()
    return redirect(url_for("transactions"))


@app.route("/transactions/delete/<int:transaction_id>", methods=["POST"])


# 64. TRANSACTIONS — DELETE MANUAL TRANSACTION

def delete_manual_transaction(transaction_id):
    if "user_id" not in session:
        return redirect(url_for("login"))
    db = None
    cursor = None
    try:
        db = get_db_connection()
        cursor = db.cursor()
        ensure_manual_transactions_table(cursor)
        cursor.execute("DELETE FROM manual_transactions WHERE id = %s AND user_id = %s", (transaction_id, session["user_id"]))
        db.commit()
        if cursor.rowcount:
            flash("Manual transaction deleted.", "success")
        else:
            flash("Transaction not found or you do not have permission to delete it.", "error")
    except Exception as e:
        if db: db.rollback()
        print("DELETE MANUAL TRANSACTION ERROR:", e)
        flash("Could not delete the transaction.", "error")
    finally:
        if cursor: cursor.close()
        if db: db.close()
    return redirect(url_for("transactions"))


# ==========================================
# PUBLIC LEGAL & META COMPLIANCE ROUTES
# ==========================================

LEGAL_EFFECTIVE_DATE = "27 December 2026"
LEGAL_CONTACT_EMAIL = "info@skiesaltairtechnologies.com"
PUBLIC_LEGAL_PATHS = frozenset({
    "/privacy-policy",
    "/data-deletion",
    "/meta/data-deletion-callback",
})

LEGAL_PAGE_CSS = r"""
.abs-legal-wrap{max-width:920px;margin:32px auto;padding:0 18px 48px;font-family:Inter,system-ui,-apple-system,sans-serif;color:#e8ecf8}
.abs-legal-card{background:#121526;border:1px solid rgba(255,255,255,.1);border-radius:18px;padding:28px;box-shadow:0 18px 48px rgba(0,0,0,.28)}
.abs-legal-top{display:flex;flex-wrap:wrap;justify-content:space-between;gap:12px;align-items:center;margin-bottom:20px;border-bottom:1px solid rgba(255,255,255,.08);padding-bottom:16px}
.abs-legal-title{margin:0;font-size:clamp(1.5rem,3vw,2.1rem);font-weight:700;color:#fff}
.abs-legal-meta{font-size:.9rem;color:#a7b1cc;margin:4px 0 0}
.abs-legal-nav{display:flex;gap:14px;flex-wrap:wrap}
.abs-legal-nav a{color:#7dd3fc;text-decoration:none;font-size:.92rem;font-weight:500}
.abs-legal-nav a:hover{text-decoration:underline}
.abs-legal-card h2{font-size:1.15rem;margin:24px 0 8px;color:#fff}
.abs-legal-card p,.abs-legal-card li{line-height:1.65;color:#cbd5e1;font-size:.98rem}
.abs-legal-card ul,.abs-legal-card ol{padding-left:20px;margin:8px 0}
.abs-legal-footer{margin-top:28px;padding-top:16px;border-top:1px solid rgba(255,255,255,.08);display:flex;flex-wrap:wrap;gap:16px;font-size:.9rem;color:#94a3b8}
.abs-legal-footer a{color:#cbd5e1;text-decoration:none}
.abs-legal-footer a:hover{color:#fff;text-decoration:underline}
@media(max-width:600px){.abs-legal-card{padding:20px;border-radius:14px}}
"""


def _safe_url_for(endpoint, **values):
    try:
        return url_for(endpoint, **values)
    except BuildError:
        return None


def _render_legal_page(page_title, heading, body_html):
    privacy_url = _safe_url_for("privacy_policy") or "/privacy-policy"
    deletion_url = _safe_url_for("data_deletion") or "/data-deletion"
    login_url = _safe_url_for("login")
    login_link_html = f'<a href="{login_url}">Sign In</a>' if login_url else ""

    html = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{page_title} — Altair Business Suite</title>
  <style>{LEGAL_PAGE_CSS}</style>
</head>
<body style="margin:0;background:#0b0d18;">
  <main class="abs-legal-wrap">
    <article class="abs-legal-card">
      <div class="abs-legal-top">
        <div>
          <h1 class="abs-legal-title">{heading}</h1>
          <p class="abs-legal-meta">Altair Business Suite (ABS) · Effective Date: {LEGAL_EFFECTIVE_DATE}</p>
        </div>
        <nav class="abs-legal-nav" aria-label="Legal navigation">
          <a href="{privacy_url}">Privacy Policy</a>
          <a href="{deletion_url}">Data Deletion</a>
          {login_link_html}
        </nav>
      </div>
      {body_html}
      <footer class="abs-legal-footer">
        <a href="{privacy_url}">Privacy Policy</a>
        <a href="{deletion_url}">Data Deletion Instructions</a>
        <span>Contact: {LEGAL_CONTACT_EMAIL}</span>
      </footer>
    </article>
  </main>
</body>
</html>"""
    return html, 200, {"Content-Type": "text/html; charset=utf-8"}


@app.route("/privacy-policy", methods=["GET"])
def privacy_policy():
    deletion_url = _safe_url_for("data_deletion") or "/data-deletion"
    body_html = f"""
      <section>
        <h2>1. Overview</h2>
        <p>Altair Business Suite (ABS) is a business operations web application operated for business account management and connected workflow integrations.</p>
      </section>
      <section>
        <h2>2. Information Handled</h2>
        <ul>
          <li><strong>Account & Profile Records:</strong> Information submitted when creating or maintaining an account and company profile.</li>
          <li><strong>Operational Records:</strong> Business data entered into enabled ABS modules (such as customers, billing records, inventory, expenses, or support items, where active in your deployment).</li>
          <li><strong>Integration Metadata:</strong> Identifiers and status metadata from connected third-party platforms only when explicitly authorized by a user.</li>
        </ul>
      </section>
      <section>
        <h2>3. Hosting, Storage & Security</h2>
        <p>Hosting, database storage, token handling, and optional third-party APIs depend on the environment variables and infrastructure configured for your deployment. Statements in this policy reflect active configuration rather than unverified external audits or certifications.</p>
      </section>
      <section>
        <h2>4. Meta Platform Integrations</h2>
        <p>Where Facebook, Instagram, or WhatsApp Business features are enabled, ABS accesses data only within user-granted permissions. Data deletion instructions are available on the <a href="{deletion_url}" style="color:#7dd3fc;">Data Deletion Instructions</a> page.</p>
      </section>
      <section>
        <h2>5. Retention & Contact</h2>
        <p>Data is retained while needed to operate the service or satisfy legal obligations. For privacy or deletion requests, contact <strong>{LEGAL_CONTACT_EMAIL}</strong>.</p>
      </section>
    """
    return _render_legal_page("Privacy Policy", "Privacy Policy", body_html)


@app.route("/data-deletion", methods=["GET"])
def data_deletion():
    code = request.args.get("code", "").strip()
    status_html = ""
    if code:
        safe_code = "".join(ch for ch in code if ch.isalnum() or ch in ("-", "_"))[:64]
        status_html = (
            f'<p><strong>Deletion Request Reference:</strong> <code>{safe_code}</code>. '
            f'If you need an update, contact <strong>{LEGAL_CONTACT_EMAIL}</strong> with this code.</p>'
        )

    body_html = f"""
      {status_html}
      <section>
        <h2>1. Account & Application Data Deletion</h2>
        <p>To request deletion of your ABS account and associated records, email <strong>{LEGAL_CONTACT_EMAIL}</strong> from your registered address with the subject <code>ABS Account Deletion Request</code> and include your organization name.</p>
      </section>
      <section>
        <h2>2. Meta (Facebook / Instagram) Data Deletion</h2>
        <ol>
          <li>Disconnect the integration inside ABS if an active disconnect control is available.</li>
          <li>Remove Altair Business Suite in your Meta account settings under <strong>Settings & Privacy → Settings → Business Integrations</strong>.</li>
          <li>Email <strong>{LEGAL_CONTACT_EMAIL}</strong> with the subject <code>Meta Data Deletion Request</code> and any relevant Page or account identifiers.</li>
        </ol>
      </section>
      <section>
        <h2>3. Statutory Retention</h2>
        <p>Records required for tax, accounting, security, or legal compliance may be retained as required by law.</p>
      </section>
    """
    return _render_legal_page("Data Deletion Instructions", "Data Deletion Instructions", body_html)


def _b64url_decode(segment):
    padded = segment + "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(padded.encode("ascii"))


def _verify_meta_signed_request(signed_request, app_secret):
    if not signed_request or "." not in signed_request:
        return None
    encoded_sig, payload = signed_request.split(".", 1)
    try:
        sig = _b64url_decode(encoded_sig)
        expected_sig = hmac.new(
            app_secret.encode("utf-8"),
            payload.encode("ascii"),
            hashlib.sha256,
        ).digest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        data = json.loads(_b64url_decode(payload).decode("utf-8"))
        return data if isinstance(data, dict) else None
    except Exception:
        return None


@app.route("/meta/data-deletion-callback", methods=["POST"])
def meta_data_deletion_callback():
    app_secret = os.environ.get("META_APP_SECRET", "").strip()
    if not app_secret:
        return jsonify({"error": "META_APP_SECRET is not configured"}), 503

    signed_request = (request.form.get("signed_request") or "").strip()
    payload = _verify_meta_signed_request(signed_request, app_secret)
    if payload is None:
        return jsonify({"error": "Invalid signed_request signature"}), 400

    confirmation_code = py_secrets.token_hex(8)
    status_url = url_for("data_deletion", code=confirmation_code, _external=True)
    return jsonify({
        "url": status_url,
        "confirmation_code": confirmation_code,
    }), 200



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "5000")), debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true")
