from playwright.sync_api import sync_playwright
from pathlib import Path
import os
import tempfile
files=[str(Path("assets/sample_images/normal_01.jpg").resolve()),str(Path("assets/sample_images/shadow_03.jpg").resolve())]
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--no-proxy-server","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
 for width,height,mobile in [(1440,1000,False),(390,844,True)]:
  page=b.new_page(viewport={"width":width,"height":height},has_touch=mobile,is_mobile=mobile,device_scale_factor=1,permissions=["camera"])
  errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
  page.goto("http://127.0.0.1:8516")
  page.get_by_text("Add documents",exact=True).wait_for(timeout=30000)
  page.locator('input[type=file]').first.set_input_files(files)
  page.get_by_role('button',name='Add selected photos').click()
  page.get_by_text("Adjust document boundary",exact=True).wait_for(timeout=30000)
  page.wait_for_timeout(1000)
  gallery=next(f for f in page.frames if f.locator(".strip").count())
  cards=gallery.locator(".thumb")
  assert cards.count()==2
  if not mobile:
   first=cards.nth(0).locator(".drag"); second=cards.nth(1)
   first.scroll_into_view_if_needed();x=first.bounding_box();y=second.bounding_box()
   page.mouse.move(x['x']+x['width']/2,x['y']+x['height']/2);page.mouse.down();page.mouse.move(y['x']+y['width']/2,y['y']+y['height']/2,steps=12);page.mouse.up();page.wait_for_timeout(1000)
   assert "shadow" in cards.nth(0).inner_text(),cards.nth(0).inner_text()
  frame=next(f for f in page.frames if f.locator(".stage").count())
  canvas=frame.locator(".stage canvas").first;canvas.scroll_into_view_if_needed();page.wait_for_timeout(400)
  frame.evaluate("document.querySelector('.stage canvas').dataset.testIdentity='retained'")
  bbox=canvas.bounding_box();pts=frame.evaluate("args.points")
  # Image aspect 900x720 (sample). Match canvas layout.
  cw,ch=bbox["width"],bbox["height"];s=min((cw-28)/900,(ch-28)/720);iw,ih=900*s,720*s
  x=bbox['x']+(cw-iw)/2+pts[0][0]*iw;y=bbox['y']+(ch-ih)/2+pts[0][1]*ih
  if mobile:
   cdp=page.context.new_cdp_session(page)
   cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
   cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+12,"y":y+10}]})
   cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
  else:
   page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+20,y+15,steps=10);page.mouse.up()
  page.wait_for_timeout(1200)
  after=frame.evaluate("args.points")
  print("viewport",width,"changed corner",pts[0],after[0],"scroll",page.evaluate("document.documentElement.scrollWidth"),"errors",errors,flush=True)
  assert pts!=after,"drag did not change the committed crop"
  assert frame.evaluate("document.querySelector('.stage canvas').dataset.testIdentity")=="retained","canvas recreated after drag"
  canvas.screenshot(path=str(Path(tempfile.gettempdir())/f"ss3-crop-{width}.png"))
  # Move a top edge: both adjacent corners must move.
  canvas.scroll_into_view_if_needed();bbox=canvas.bounding_box();cw,ch=bbox["width"],bbox["height"]
  scale=min((cw-28)/900,(ch-28)/720);iw,ih=900*scale,720*scale
  center=[(after[0][0]+after[1][0])/2,(after[0][1]+after[1][1])/2]
  x=bbox["x"]+(cw-iw)/2+center[0]*iw;y=bbox["y"]+(ch-ih)/2+center[1]*ih
  if mobile:
   cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
   cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x,"y":y+11}]})
   cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
  else:
   page.mouse.move(x,y);page.mouse.down();page.mouse.move(x,y+17,steps=10);page.mouse.up()
  page.wait_for_timeout(1200)
  edge_after=frame.evaluate("args.points");assert edge_after[0]!=after[0] and edge_after[1]!=after[1],(edge_after,after)
  assert edge_after[2:]==after[2:];print("edge drag passed",width,flush=True)
  # Check source continues to work and preview confirm for native camera path.
  page.get_by_text("Camera",exact=True).first.click();page.wait_for_timeout(700)
  camera=next(f for f in page.frames if f.locator("#native").count())
  camera.locator("#native").set_input_files(files[0]);camera.get_by_text("Retake",exact=True).click()
  assert page.get_by_text("Pages · 2",exact=True).is_visible()
  camera.locator("#native").set_input_files(files[0]);camera.get_by_text("Confirm & add page",exact=True).click()
  page.wait_for_timeout(1400)
  assert page.get_by_text("Pages · 3",exact=True).is_visible(),"camera confirmation not added"
  if not mobile:
   camera.get_by_text("Start live camera",exact=True).click();page.wait_for_timeout(1000)
   print("live-check",camera.locator(".hint").first.inner_text(),flush=True)
   if camera.get_by_text("Capture",exact=True).is_enabled():
    camera.get_by_text("Capture",exact=True).click();page.wait_for_timeout(600)
    print("simulated-capture",camera.locator(".hint").first.inner_text(),flush=True)
  if mobile:
   page.set_viewport_size({"width":844,"height":390});page.wait_for_timeout(500)
   assert page.evaluate("document.documentElement.scrollWidth")<=844
  assert not errors,errors
  page.close()
 b.close()
