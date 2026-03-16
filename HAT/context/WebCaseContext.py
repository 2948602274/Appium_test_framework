import atexit

import allure
from allure_commons.types import AttachmentType
from selenium.webdriver import DesiredCapabilities

from HAT.core.globalContext import g_context
from selenium import webdriver

from HAT.keywords.web_keywords import Keywords
from selenium.webdriver.chrome.service import Service as Chrome_Service
from selenium.webdriver.chrome.options import Options as ChromeOptions
from selenium.webdriver.firefox.service import Service as Firefox_Service
from selenium.webdriver.firefox.options import Options as FirefoxOptions
from selenium.webdriver.ie.service import Service as Ie_Service
from selenium.webdriver.ie.options import Options as IeOptions

_global_driver_obj=None


def cleanup_shared_driver():
    """安全释放全局浏览器对象。"""
    global _global_driver_obj
    if _global_driver_obj is not None:
        try:
            try:
                _global_driver_obj.quit()
            except:
                try:
                    _global_driver_obj.close()
                except:
                    import os
                    import signal
                    if hasattr(_global_driver_obj, 'service') and _global_driver_obj.service.process:
                        try:
                            os.kill(_global_driver_obj.service.process.pid, signal.SIGTERM)
                        except:
                            pass
        except Exception:
            pass
        finally:
            _global_driver_obj = None


atexit.register(cleanup_shared_driver)


class WebCaseContext:
    def __init__(self):
        self.driver=None
        self.keywords=None

    def init_driver(self):
        driver_class={
            "remote": {"driver": webdriver.Remote},
            "chrome": {"driver": webdriver.Chrome,
                       "service":Chrome_Service,
                       "options":ChromeOptions,
                       "capabilities":DesiredCapabilities.CHROME
                       },
            "firefox": {"driver": webdriver.Firefox,
                        "service": Firefox_Service,
                        "options": FirefoxOptions,
                        "capabilities": DesiredCapabilities.FIREFOX
                        },
            "ie": {"driver": webdriver.Ie,
                        "service": Ie_Service,
                        "options": IeOptions,
                        "capabilities": DesiredCapabilities.INTERNETEXPLORER
                        },
        }

        _browser_config=g_context().get_dict("_浏览器")
        grid_url=_browser_config.get("grid_url",None)
        options=_browser_config.get("options",None)
        capability=_browser_config.get("capability",None)
        browser_name=capability.get("browserName", None)

        service=None
        driver_path=_browser_config.get("driver_path",None)
        if driver_path is not None:
            service=driver_class[browser_name.lower()]['service'](driver_path)

        browser_options=driver_class[browser_name.lower()]["options"]()
        if options is not None and len(options)>0:
            args=options.get("args",[])
            for arg in args:
                browser_options.add_argument(arg)

        if grid_url is not None and len(grid_url)!=0:
            driver=webdriver.Remote(command_executor=_browser_config["grid_url"],
                             options=browser_options)
        else:
            driver=driver_class[browser_name.lower()]['driver'](
                service=service,
                options=browser_options
            )
        return  driver

    def init_keywords(self):
        session_reuse=g_context().get_dict("session_reuse")
        if session_reuse is not None and session_reuse==True:
            global _global_driver_obj
            if _global_driver_obj is None:
                _global_driver_obj = self.init_driver()
            self.driver=_global_driver_obj
        else:
            self.driver = self.init_driver()
        self.keywords = Keywords(self.driver)
        return self.keywords

    def release(self):
        try:
            self.add_video_like_slideshow(self.keywords.screen_shots)
            session_reuse=g_context().get_dict("session_reuse")
            if (session_reuse is  None or session_reuse==False) and  self.driver is not None:
                self.driver.quit()
        except Exception as e:
            print(e)

    def add_video_like_slideshow(self, base64_images, title="录屏回放"):
        """
        添加视频效果的图片轮播到Allure报告

        :param base64_images: base64图片
        :param title: 在报告中显示的标题
        """

        html_content = f"""
               <div class="video-like-slideshow" style="max-width: 800px; margin: 20px auto; position: relative; overflow: hidden; height: 550px; background: #000; border-radius: 8px;">
           <div id="slideshow-container" style="position: relative; height: calc(100% - 80px);">
               <!-- 图片会动态插入到这里 -->
           </div>
           <div id="caption-container" style="position: absolute; bottom: 40px; left: 0; right: 0; text-align: center; color: white; padding: 0 20px; z-index: 10;">
               <!-- 文字说明会动态插入到这里 -->
           </div>
           <div style="position: absolute; bottom: 0; left: 0; right: 0; height: 3px; background: rgba(255,255,255,0.2); z-index: 5;">
               <div id="progress-bar" style="height: 100%; width: 0%; background: #ff4757; transition: width 0.1s linear;"></div>
           </div>
       </div>

       <style>
           .slide {{
               position: absolute;
               top: 0;
               left: 0;
               width: 100%;
               height: 100%;
               object-fit: contain;
               opacity: 0;
               transition: opacity 1.2s ease;
               will-change: opacity;
               z-index: 1;
               background: #000;
           }}

           .slide.active {{
               opacity: 1;
               z-index: 2;
           }}

           .caption {{
               position: absolute;
               width: 100%;
               opacity: 0;
               transition: opacity 0.5s ease;
               font-size: 18px;
               text-shadow: 1px 1px 3px rgba(0,0,0,0.8);
           }}

           .caption.active {{
               opacity: 1;
           }}
       </style>

       <script>
           // 图片和对应的文字说明数据
           const slidesData = {base64_images}

           const container = document.getElementById('slideshow-container');
           const captionContainer = document.getElementById('caption-container');
           const progressBar = document.getElementById('progress-bar');
           let currentIndex = 0;
           let slides = [];
           let captions = [];
           const intervalDuration = 3000; // 每张图片显示3秒
           let intervalId = null;
           let progressIntervalId = null;
           let totalDuration = slidesData.length * intervalDuration;
           let elapsedTime = 0;

           // 初始化轮播
           function initSlideshow() {{
               // 创建图片元素和文字说明
               slidesData.forEach((data, index) => {{
                   // 创建图片元素
                   const slide = document.createElement('img');
                   slide.className = 'slide';
                   slide.src = data.image;
                   container.appendChild(slide);
                   slides.push(slide);

                   // 创建文字说明元素
                   const caption = document.createElement('div');
                   caption.className = 'caption';
                   caption.textContent = data.caption;
                   captionContainer.appendChild(caption);
                   captions.push(caption);

                   // 激活第一张
                   if (index === 0) {{
                       slide.classList.add('active');
                       caption.classList.add('active');
                   }}
               }});

               startSlideshow();
               startTotalProgressBar();
           }}

           // 更新总进度条
           function startTotalProgressBar() {{
               clearInterval(progressIntervalId);
               progressBar.style.width = '0%';
               elapsedTime = 0;

               progressIntervalId = setInterval(() => {{
                   elapsedTime += 100;
                   const progress = (elapsedTime % totalDuration) / totalDuration * 100;
                   progressBar.style.width = `${{progress}}%`;
               }}, 100);
           }}

           // 切换到下一张
           function nextSlide() {{
               // 隐藏当前图片和文字
               slides[currentIndex].classList.remove('active');
               captions[currentIndex].classList.remove('active');

               // 计算下一张索引
               currentIndex = (currentIndex + 1) % slidesData.length;

               // 显示下一张图片和文字
               slides[currentIndex].classList.add('active');
               captions[currentIndex].classList.add('active');
           }}

           // 开始自动轮播
           function startSlideshow() {{
               if (!intervalId) {{
                   intervalId = setInterval(nextSlide, intervalDuration);
               }}
           }}

           // 页面加载完成后初始化
           window.addEventListener('DOMContentLoaded', initSlideshow);
       </script>
               """

        allure.attach(html_content, name=title, attachment_type=AttachmentType.HTML)

