from django.contrib import admin
from django.urls import path
from django.contrib.auth import authenticate,login,logout
from django.contrib.auth.models import User
from django.http import HttpResponse,JsonResponse
from django.shortcuts import redirect
from django.middleware.csrf import get_token
from django.views.decorators.csrf import csrf_exempt
from html import escape as e
import json
from pathlib import Path
D=[dict(id=i,full_name=n,short_name=n,city=c,state=s,address=a,zip=z,lat=la,long=lo) for i,(n,c,s,a,z,la,lo) in enumerate([('Prairie Auto','Wichita','Kansas','120 Main St','67202',37.68,-97.33),('Sunflower Motors','Topeka','Kansas','25 Oak St','66603',39.05,-95.67),('Metro Cars','Boston','Massachusetts','18 Park St','02108',42.36,-71.06),('Lakeside Autos','Chicago','Illinois','44 Lake St','60601',41.88,-87.63)],1)]
C=[{'CarMake':a,'CarModel':b} for a,b in [('Toyota','Camry'),('Honda','Civic'),('Ford','Mustang'),('Toyota','RAV4')]]
P=Path(__file__).with_name('reviews.json')
def reviews(): return json.loads(P.read_text()) if P.exists() else [{'dealer':1,'name':'Alex','review':'Helpful staff and excellent service.','sentiment':'positive','car_make':'Toyota','car_model':'Camry','car_year':2023,'purchase':True,'purchase_date':'2025-01-01'}]
def sentiment(t): return 'negative' if any(x in t.lower() for x in ['bad','terrible','poor','awful']) else 'positive' if any(x in t.lower() for x in ['great','fantastic','excellent','helpful','good','love']) else 'neutral'
def page(r,title,body):
 auth=f'{e(r.user.username)} · <a href="/logout/">Logout</a>' if r.user.is_authenticated else '<a href="/login/">Login</a> <a href="/register/">Register</a>'
 return HttpResponse(f'''<!doctype html><html><head><meta charset="utf-8"><title>{title}</title><style>body{{font:16px Arial;margin:0;color:#243142;background:#f5f7fa}}nav{{background:#183b58;color:white;padding:22px;display:flex;gap:24px;align-items:center}}nav a{{color:white;text-decoration:none}}nav span{{margin-left:auto}}main{{max-width:1100px;margin:35px auto;background:white;padding:30px;border-radius:8px}}table{{border-collapse:collapse;width:100%}}td,th{{padding:15px;border-bottom:1px solid #ddd;text-align:left}}th{{background:#e7eef5}}input,select,textarea,button{{padding:10px;margin:5px;border:1px solid #b8c5d2;border-radius:4px}}button{{background:#17649a;color:white}}a{{color:#17649a}}article{{border:1px solid #ddd;padding:20px;margin:16px 0}}label{{display:block;margin-top:8px}}</style></head><body><nav><b>Best Cars Dealership</b><a href="/">Home</a><a href="/about/">About Us</a><a href="/contact/">Contact Us</a><span>{auth}</span></nav><main><h1>{title}</h1>{body}</main></body></html>''')
def token(r): return f'<input type="hidden" name="csrfmiddlewaretoken" value="{get_token(r)}">'
def home(r):
 s=r.GET.get('state','All'); ds=[d for d in D if s=='All' or d['state']==s]; opts=''.join(f'<option {"selected" if x==s else ""}>{x}</option>' for x in ['All','Kansas','Massachusetts','Illinois']); logged=r.user.is_authenticated
 rows=''.join('<tr>'+''.join(f'<td>{v}</td>' for v in [d['id'],f'<a href="/dealer/{d["id"]}">{d["full_name"]}</a>',d['city'],d['address'],d['zip'],d['state']]+([f'<a href="/postreview/{d["id"]}">Review Dealer</a>'] if logged else []))+'</tr>' for d in ds)
 return page(r,'Dealerships',f'<form>Filter by State: <select name="state" onchange="this.form.submit()">{opts}</select></form><table><tr><th>ID</th><th>Dealer Name</th><th>City</th><th>Address</th><th>Zip</th><th>State</th>{"<th>Review Dealer</th>" if logged else ""}</tr>{rows}</table>')
def signin(r):
 msg=''
 if r.method=='POST':
  u=authenticate(r,username=r.POST.get('username'),password=r.POST.get('password'))
  if u: login(r,u); return redirect('/')
  msg='Invalid credentials'
 return page(r,'Login',f'<p>{msg}</p><form method="post">{token(r)}<label>Username</label><input name="username" required><label>Password</label><input type="password" name="password" required><br><button>Login</button></form>')
def register(r):
 msg=''
 if r.method=='POST':
  p=r.POST
  if not User.objects.filter(username=p['username']).exists():
   User.objects.create_user(p['username'],p['email'],p['password'],first_name=p['first'],last_name=p['last']); return redirect('/login/')
  msg='Username already exists'
 return page(r,'Register',f'<p>{msg}</p><form method="post">{token(r)}'+''.join(f'<label>{label}</label><input name="{name}" type="{typ}" required>' for label,name,typ in [('Username','username','text'),('First Name','first','text'),('Last Name','last','text'),('Email','email','email'),('Password','password','password')])+'<br><button>Register</button></form>')
def signout(r): logout(r); return redirect('/')
def detail(r,id):
 d=next((d for d in D if d['id']==id),None)
 if not d:return HttpResponse('Not found',status=404)
 cards=''.join(f'<article><b>{e(x["name"])}</b> · {e(x["sentiment"])}<p>{e(x["review"])}</p><small>{e(x.get("car_make",""))} {e(x.get("car_model",""))} {x.get("car_year","")}</small></article>' for x in reversed(reviews()) if x['dealer']==id)
 return page(r,d['full_name'],f'<p>{d["address"]}, {d["city"]}, {d["state"]} {d["zip"]}</p><h2>Customer Reviews</h2>{cards}'+(f'<a href="/postreview/{id}">Post Review</a>' if r.user.is_authenticated else ''))
def post(r,id):
 if not r.user.is_authenticated:return redirect('/login/')
 if r.method=='POST':
  p=r.POST; xs=reviews(); xs.append(dict(dealer=id,name=r.user.username,review=p['review'],sentiment=sentiment(p['review']),car_make=p['make'],car_model=p['model'],car_year=int(p['year']),purchase='purchase' in p,purchase_date=p['date'])); P.write_text(json.dumps(xs)); return redirect(f'/dealer/{id}')
 return page(r,'Post Review',f'<form method="post">{token(r)}<label>Review</label><textarea name="review" required rows="5" cols="60"></textarea><label><input type="checkbox" name="purchase"> Purchased a car</label><label>Purchase Date</label><input type="date" name="date"><label>Car Make</label><select name="make"><option>Toyota</option><option>Honda</option><option>Ford</option></select><label>Car Model</label><select name="model"><option>Camry</option><option>Civic</option><option>Mustang</option><option>RAV4</option></select><label>Car Year</label><input type="number" name="year" value="2023" required><br><button>Submit Review</button></form>')
def dealers(r,state='All'):return JsonResponse({'status':200,'dealers':[d for d in D if state=='All' or d['state']==state]})
def dealer(r,id):return JsonResponse({'status':200,'dealer':next((d for d in D if d['id']==id),None)})
def rev(r,id):return JsonResponse({'status':200,'reviews':[x for x in reviews() if x['dealer']==id]})
@csrf_exempt
def api_login(r):
 p=json.loads(r.body or '{}'); u=authenticate(r,username=p.get('userName'),password=p.get('password'))
 if u:login(r,u);return JsonResponse({'userName':u.username,'status':'Authenticated'})
 return JsonResponse({'status':'Invalid credentials'},status=401)
def api_logout(r):
 n=r.user.username;logout(r);return JsonResponse({'userName':n,'status':200})
urlpatterns=[path('admin/',admin.site.urls),path('',home),path('dealers/',home),path('login/',signin),path('logout/',signout),path('register/',register),path('dealer/<int:id>',detail),path('postreview/<int:id>',post),path('about/',lambda r:page(r,'About Us','<p>Best Cars is a demonstration dealership directory for learning full-stack development.</p>')),path('contact/',lambda r:page(r,'Contact Us','<p>Demo contact: support@example.com</p>')),path('djangoapp/login',api_login),path('djangoapp/logout',api_logout),path('djangoapp/get_dealers',dealers),path('djangoapp/get_dealers/<str:state>',dealers),path('djangoapp/dealer/<int:id>',dealer),path('djangoapp/reviews/dealer/<int:id>',rev),path('djangoapp/get_cars',lambda r:JsonResponse({'CarModels':C})),path('fetchDealers',dealers),path('fetchDealers/<str:state>',dealers),path('fetchDealer/<int:id>',dealer),path('fetchReviews/dealer/<int:id>',rev),path('analyze/<str:text>',lambda r,text:JsonResponse({'sentiment':sentiment(text)}))]
