"""Run against a local Streamlit server with an isolated SMARTSCAN_DATA_DIR."""
from playwright.sync_api import sync_playwright,expect
from pathlib import Path
import os, tempfile
files=[str(Path("assets/sample_images/"+n).resolve()) for n in ["normal_01.jpg","shadow_03.jpg"]]
URL=os.environ.get("SMARTSCAN_TEST_URL","http://127.0.0.1:8516")
def frame_with(page,selector):
    page.locator("iframe").first.wait_for(timeout=30000)
    for _ in range(80):
        for f in page.frames:
            try:
                if f.locator(selector).count(): return f
            except Exception: continue
        page.wait_for_timeout(250)
    raise AssertionError(f"Frame with {selector} not found")
def drag(page,x,y,dx,dy,mobile):
    if mobile:
        cdp=page.context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent",{"type":"touchStart","touchPoints":[{"x":x,"y":y}]})
        cdp.send("Input.dispatchTouchEvent",{"type":"touchMove","touchPoints":[{"x":x+dx,"y":y+dy}]})
        cdp.send("Input.dispatchTouchEvent",{"type":"touchEnd","touchPoints":[]})
    else:
        page.mouse.move(x,y);page.mouse.down();page.mouse.move(x+dx,y+dy,steps=10);page.mouse.up()
with sync_playwright() as p:
    b=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH") or None,headless=True,args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu","--no-proxy-server","--use-fake-device-for-media-stream","--use-fake-ui-for-media-stream"])
    for width,height,mobile in [(1440,1000,False),(390,844,True)]:
        page=b.new_page(viewport={"width":width,"height":height},has_touch=mobile,is_mobile=mobile,device_scale_factor=1,permissions=["camera"],accept_downloads=True)
        page.set_default_timeout(30000)
        errors=[];page.on("pageerror",lambda e:errors.append(str(e)))
        page.goto(URL)
        page.get_by_role("heading",name="Scan a document").wait_for()
        page.get_by_role("button",name="Upload Images").wait_for();page.wait_for_timeout(400)
        page.screenshot(path=f"/tmp/smartscan-home-{width}.png",full_page=True)
        page.locator('input[type=file]').first.set_input_files(files)
        page.get_by_role('button',name='Add images',exact=True).click()
        page.get_by_role("heading",name="Crop",exact=True).wait_for()
        gallery=frame_with(page,".strip")
        cards=gallery.locator(".thumb");assert cards.count()==2
        if not mobile:
            first=cards.nth(0).locator(".drag");second=cards.nth(1)
            first.scroll_into_view_if_needed();x=first.bounding_box();y=second.bounding_box()
            page.mouse.move(x['x']+x['width']/2,x['y']+x['height']/2);page.mouse.down();page.mouse.move(y['x']+y['width']/2,y['y']+y['height']/2,steps=12);page.mouse.up()
            page.wait_for_timeout(1000);assert "shadow" in cards.nth(0).inner_text()
        frame=frame_with(page,".stage")
        canvas=frame.locator(".stage canvas").first;canvas.scroll_into_view_if_needed();page.wait_for_timeout(300)
        frame.evaluate("document.querySelector('.stage canvas').dataset.testIdentity='retained'")
        bbox=canvas.bounding_box();pts=frame.evaluate("args.points")
        cw,ch=bbox["width"],bbox["height"];scale=min((cw-28)/900,(ch-28)/720);iw,ih=900*scale,720*scale
        x=bbox['x']+(cw-iw)/2+pts[0][0]*iw;y=bbox['y']+(ch-ih)/2+pts[0][1]*ih
        drag(page,x,y,12 if mobile else 20,10 if mobile else 15,mobile)
        page.wait_for_timeout(1100)
        after=frame.evaluate("args.points")
        assert pts!=after,(width,pts,after)
        assert frame.evaluate("document.querySelector('.stage canvas').dataset.testIdentity")=="retained"
        print("crop drag passed",width,flush=True)
        # Move a boundary edge, retaining the other two corners.
        canvas.scroll_into_view_if_needed();bbox=canvas.bounding_box()
        cw,ch=bbox["width"],bbox["height"];scale=min((cw-28)/900,(ch-28)/720);iw,ih=900*scale,720*scale
        center=[(after[0][0]+after[1][0])/2,(after[0][1]+after[1][1])/2]
        x=bbox["x"]+(cw-iw)/2+center[0]*iw;y=bbox["y"]+(ch-ih)/2+center[1]*ih
        drag(page,x,y,0,11 if mobile else 17,mobile);page.wait_for_timeout(1000)
        moved=frame.evaluate("args.points");assert moved[0]!=after[0] and moved[1]!=after[1] and moved[2:]==after[2:]
        print("edge drag passed",width,flush=True)
        page.screenshot(path=f"/tmp/smartscan-crop-{width}.png",full_page=True)
        page.get_by_role("button",name="Add Page",exact=False).first.click()
        page.get_by_role("button",name="Scan Document").click()
        camera=frame_with(page,"#native")
        if not mobile:
            camera.get_by_role("button",name="Live camera").click()
            camera.get_by_role("button",name="Capture",exact=True).wait_for()
            for _ in range(20):
                if camera.get_by_role("button",name="Capture",exact=True).is_enabled():break
                page.wait_for_timeout(200)
            assert camera.get_by_role("button",name="Capture",exact=True).is_enabled(),camera.locator(".hint").first.inner_text()
            camera.get_by_role("button",name="Capture",exact=True).click()
            camera.get_by_role("button",name="Use photo").wait_for()
            expect(camera.get_by_role("button",name="Use photo")).to_be_enabled(timeout=15000)
            camera.get_by_role("button",name="Retake").click()
            print("simulated live camera passed",flush=True)
        camera.locator("#native").set_input_files(files[0])
        camera.get_by_role("button",name="Retake").click()
        camera.locator("#native").set_input_files(files[1])
        camera.get_by_role("button",name="Use photo").click()
        page.get_by_role("heading",name="Crop",exact=True).wait_for()
        gallery=frame_with(page,".strip")
        assert gallery.locator(".thumb").count()==3
        page.get_by_role("button",name="Next: Enhance").click()
        page.get_by_role("heading",name="Enhance",exact=True).wait_for()
        filt=frame_with(page,".filters")
        filt.get_by_role("button",name="Black & White",exact=True).click()
        page.wait_for_timeout(1200)
        assert filt.get_by_role("button",name="Black & White",exact=True).get_attribute("aria-pressed")=="true"
        page.screenshot(path=f"/tmp/smartscan-enhance-{width}.png",full_page=True)
        page.get_by_role("button",name="Next: Review").click()
        page.get_by_role("heading",name="Review document").wait_for(timeout=60000)
        page.get_by_role("button",name="Export",exact=True).click()
        page.get_by_role("button",name="Prepare download").click()
        download=page.get_by_role("button",name="Download ·",exact=False)
        download.wait_for(timeout=60000)
        with page.expect_download() as dl: download.click()
        assert Path(dl.value.path()).read_bytes().startswith(b"%PDF")
        page.keyboard.press("Escape")
        page.get_by_role("button",name="Save",exact=False).first.click()
        page.get_by_role("button",name="All documents",exact=False).wait_for()
        page.get_by_role("button",name="Edit pages",exact=False).wait_for()
        page.wait_for_timeout(300)
        page.screenshot(path=f"/tmp/smartscan-saved-{width}.png",full_page=True)
        if mobile:
            page.set_viewport_size({"width":844,"height":390});page.wait_for_timeout(500)
            assert page.evaluate("document.documentElement.scrollWidth")<=844
        else:
            assert page.evaluate("document.documentElement.scrollWidth")<=width
        assert not errors,errors
        print("upload, camera file, crop, filter, PDF and save passed",width,flush=True)
        page.locator(".st-key-main_nav [data-testid=stRadioOption]").filter(has_text="Settings").click()
        page.get_by_role("heading",name="Settings",exact=True).wait_for()
        page.get_by_text("Dark",exact=True).click()
        page.get_by_role("button",name="Save preferences").click()
        page.wait_for_timeout(700)
        assert page.locator(".stApp").evaluate("el=>getComputedStyle(el).backgroundColor")=="rgb(18, 24, 32)"
        page.screenshot(path=f"/tmp/smartscan-dark-{width}.png")
        # Restore light for the next test session.
        page.get_by_text("Light",exact=True).click()
        page.get_by_role("button",name="Save preferences").click()
        page.wait_for_timeout(500)
        print("dark preference passed",width,flush=True)
        page.close()
    b.close()
