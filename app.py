from flask import Flask,render_template,request,redirect,url_for,session,flash,jsonify
import csv,os,json
from datetime import datetime
from werkzeug.security import generate_password_hash,check_password_hash
app=Flask(__name__); app.secret_key="change-this-production-secret"
D="data"
def rows(n):
 with open(os.path.join(D,n),encoding="utf-8") as f:return list(csv.DictReader(f))
def write(n,data,fields):
 with open(os.path.join(D,n),"w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(data)
def products(): return rows("products.csv")
@app.context_processor
def ctx(): return dict(cart_count=sum(session.get("cart",{}).values()))
@app.route("/")
def index(): return render_template("index.html",products=products()[:8])
@app.route("/products")
def product_list(): return render_template("products.html",products=products())
@app.route("/product/<pid>")
def product(pid):
 p=next((x for x in products() if x["id"]==pid),None)
 return render_template("product.html",p=p,related=products()[:4]) if p else ("Not found",404)
@app.route("/register",methods=["GET","POST"])
def register():
 if request.method=="POST":
  u=rows("users.csv")
  if any(x["email"]==request.form["email"] for x in u): flash("Email already registered");return redirect(url_for("register"))
  u.append({"id":len(u)+1,"name":request.form["name"],"email":request.form["email"],"password":generate_password_hash(request.form["password"]),"phone":request.form.get("phone",""),"address":"","role":"user"})
  write("users.csv",u,["id","name","email","password","phone","address","role"]);flash("Account created. Please login.");return redirect(url_for("login"))
 return render_template("register.html")
@app.route("/login",methods=["GET","POST"])
def login():
 if request.method=="POST":
  u=next((x for x in rows("users.csv") if x["email"]==request.form["email"]),None)
  if u and check_password_hash(u["password"],request.form["password"]): session["user"]=u;return redirect(url_for("index"))
  flash("Invalid email or password")
 return render_template("login.html")
@app.route("/logout")
def logout(): session.clear();return redirect(url_for("index"))
@app.route("/add/<pid>")
def add(pid): c=session.get("cart",{});c[pid]=c.get(pid,0)+1;session["cart"]=c;flash("Added to cart");return redirect(request.referrer or url_for("cart"))
@app.route("/cart")
def cart():
 ps={p["id"]:p for p in products()}; items=[(ps[k],v) for k,v in session.get("cart",{}).items() if k in ps]
 return render_template("cart.html",items=items)
@app.route("/remove/<pid>")
def remove(pid): c=session.get("cart",{});c.pop(pid,None);session["cart"]=c;return redirect(url_for("cart"))
@app.route("/checkout",methods=["GET","POST"])
def checkout():
 if "user" not in session:return redirect(url_for("login"))
 if request.method=="POST":
  o=rows("orders.csv"); ps={p["id"]:p for p in products()}; c=session.get("cart",{});total=sum(float(ps[k]["price"])*v for k,v in c.items() if k in ps)
  o.append({"id":f"SH{1001+len(o)}","user_email":session["user"]["email"],"items":json.dumps(c),"status":"Confirmed","date":datetime.now().strftime("%d %b %Y"),"price":round(total*1.05+99,2)})
  write("orders.csv",o,["id","user_email","items","status","date","price"]);session["cart"]={};flash("Order placed successfully!");return redirect(url_for("orders"))
 return render_template("checkout.html")
@app.route("/orders")
def orders(): return render_template("orders.html",orders=[o for o in rows("orders.csv") if session.get("user",{}).get("email")==o["user_email"]])
@app.route("/profile",methods=["GET","POST"])
def profile(): return render_template("profile.html")
@app.route("/admin")
def admin():
 if session.get("user",{}).get("role")!="admin":return redirect(url_for("login"))
 return render_template("admin.html",users=rows("users.csv"),orders=rows("orders.csv"),products=products())
if __name__=="__main__": app.run(debug=True)
