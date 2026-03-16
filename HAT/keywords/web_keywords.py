import sys
import time
from base64 import b64decode

import allure
import pymysql
from ddddocr import DdddOcr
from loguru import logger
from pymysql import cursors
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

from HAT.core.globalContext import g_context


class Keywords:
    def __init__(self, driver):
        self.driver = driver
        self.screen_shots = []

    @allure.step("访问网址")
    def 访问网址(self, **kwargs):
        self.driver.get(kwargs["网址"])

    def wait_for_element(self, locator):
        try:
            return WebDriverWait(self.driver, 10).until(EC.visibility_of_all_elements_located(locator))
        except Exception as e:
            print(e)

    @allure.step("找元素")
    def find_element(self, **kwargs):
        all_ele_data = g_context().get_dict("_WEB页面元素")
        key = str(kwargs["_页面元素"])
        ele_data = all_ele_data[key]
        locator_type_map = {
            "id": By.ID,
            "name": By.NAME,
            "class": By.CLASS_NAME,
            "xpath": By.XPATH,
            "By.ID": By.ID,
        }
        locator_type = locator_type_map.get(ele_data["定位方式"], None)
        locator = (locator_type, ele_data["目标对象"])
        elements = self.wait_for_element(locator)
        if len(elements) == 1:
            return elements[0]
        index = int(kwargs.get("INDEX", 0))
        return elements[index]

    @allure.step("点击元素")
    def 点击元素(self, **kwargs):
        self.show_log("点击数据显示出来", kwargs)
        element = self.find_element(**kwargs)
        element.click()
        self.get_screenshot()

    @allure.step("输入内容")
    def 输入内容(self, **kwargs):
        self.show_log("输入数据显示出来", kwargs)
        element = self.find_element(**kwargs)
        element.send_keys(kwargs["数据内容"])
        self.get_screenshot()

    @allure.step("关闭浏览器")
    def 关闭浏览器(self):
        self.driver.quit()

    @allure.step("窗口最大化")
    def 窗口最大化(self):
        self.driver.maximize_window()

    @allure.step("强制等待")
    def 强制等待(self, **kwargs):
        time.sleep(int(kwargs["数据内容"]))

    @allure.step("获取元素文本")
    def 获取元素文本(self, **kwargs):
        try:
            element = self.find_element(**kwargs)
            ex_data = element.text
            print("获取文本值", ex_data)
            g_context().set_dict(kwargs["变量名"], ex_data)
            logger.info(f"获取文本值成功{ex_data}")
        except Exception as e:
            logger.error(f"获取文本值失败{e}")
            raise

    def 获取元素文本2(self, **kwargs):
        all_ele_data = g_context().get_dict("_WEB页面元素")
        key = str(kwargs["_页面元素"])
        ele_data = all_ele_data[key]
        value = WebDriverWait(self.driver, 10).until(
            lambda x: x.find_element(ele_data["定位方式"], ele_data["目标对象"]).text
        )
        g_context().set_dict(kwargs["变量名"], value)

    @allure.step("断言文本")
    def 断言文本(self, **kwargs):
        self.show_log("断言数据显示出来", kwargs)
        comparators = {
            ">": lambda a, b: a > b,
            ">=": lambda a, b: a >= b,
            "<": lambda a, b: a < b,
            "<=": lambda a, b: a <= b,
            "==": lambda a, b: a == b,
            "!=": lambda a, b: a != b,
            "in": lambda a, b: a in b,
            "not in": lambda a, b: a not in b,
        }
        message = kwargs.get("错误信息", None)
        operators = kwargs.get("比较符", "==")
        if operators not in comparators:
            raise Exception(f"{operators} 不在比较器中")
        if not comparators[operators](kwargs["预期结果"], kwargs["实际结果"]):
            if message:
                raise Exception(message)
            raise Exception(f'{kwargs["实际结果"]} {operators} {kwargs["预期结果"]} 失败')

    def 断言文本相等(self, **kwargs):
        kwargs.update({"比较符": "=="})
        self.断言文本(**kwargs)

    def 断言文本包含(self, **kwargs):
        kwargs.update({"比较符": "in"})
        self.断言文本(**kwargs)

    def 断言文本不相等(self, **kwargs):
        kwargs.update({"比较符": "!="})
        self.断言文本(**kwargs)

    def 断言数字相等(self, **kwargs):
        kwargs.update({"比较符": "==", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 断言数字不相等(self, **kwargs):
        kwargs.update({"比较符": "!=", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 断言数字大于(self, **kwargs):
        kwargs.update({"比较符": ">", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 断言数字小于(self, **kwargs):
        kwargs.update({"比较符": "<", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 断言数字大于等于(self, **kwargs):
        kwargs.update({"比较符": ">=", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 断言数字小于等于(self, **kwargs):
        kwargs.update({"比较符": "<=", "断言类型": "数字"})
        self.断言文本(**kwargs)

    def 提取数据MYSQL(self, **kwargs):
        db_config = g_context().get_dict("_数据库")[kwargs["_数据库"]]
        config = {"cursorclass": cursors.DictCursor}
        config.update(db_config)
        con = pymysql.connect(**config)
        cursor = con.cursor()
        sql = kwargs["SQL"]
        cursor.execute(sql)
        rs = cursor.fetchall()
        cursor.close()
        con.close()

        var_names = kwargs.get("变量名", [])
        result = {}
        if not var_names:
            for i, item in enumerate(rs, start=1):
                for key, value in item.items():
                    result[f"{key}_{i}"] = value
        else:
            field_length = len(rs[0]) if rs else 0
            if len(var_names) != field_length:
                raise Exception("变量名数量和数据库字段数量不一致")
            for idx, item in enumerate(rs, start=1):
                for col_idx, key in enumerate(item):
                    result[f"{var_names[col_idx]}_{idx}"] = item[key]
        g_context().set_by_dict(result)
        print("数据库查询结果的全局变量", g_context().show_dict())

    def show_log(self, data_name, data=None):
        logger.debug(f"-------------Log:{data_name}------------")
        logger.debug(f"{data_name}:{data}")
        logger.debug(f"-----------------END Log:{data_name}")

    def get_screenshot(self):
        img_base64 = self.driver.get_screenshot_as_base64()
        from HAT.utils.allure_step_logger import _current_step_name

        self.screen_shots.append({
            "image": f"data:image/png;base64,{img_base64}",
            "caption": _current_step_name.get(),
        })
        allure.attach(b64decode(img_base64.encode("ascii")), "截图", allure.attachment_type.PNG)
    #具体执行点击事件
    # def click_loacation(self,**kwargs):
    #     #拿到坐标进行点击x,y
    #     coordinate=kwargs['坐标']
    #     x_coordinate = float(coordinate.split(',')[0].strip())
    #     y_coordinate = float(coordinate.split(',')[1].strip())
    #     action_builder = ActionBuilder(self.driver)
    #     action_builder.pointer_action.move_to_location(x_coordinate, y_coordinate).click()
    #     action_builder.perform()
    #
    # #具体执行输入
    # def input_location(self,**kwargs):
    #     self.click_loacation(坐标=kwargs['坐标'])
    #     #激活输入框输入
    #     self.driver.switch_to.active_element.send_keys(kwargs['文本'])
    #
    # #提取文本
    # def store_text(self,**kwargs):
    #     g_context().set_dict(kwargs["变量名"], kwargs["变量值"])
    #
    # def AI操作(self,**kwargs):
    #     import base64, json, os, re, time, uuid
    #     from openai import OpenAI
    #     # 创建一个对象，用于执行 AI 指令  只是拿到
    #     ai_client = OpenAI(
    #         #从全局变量中拿到密钥，暂时还没用
    #         api_key=g_context().get_dict("HAT_LLM_API_KEY"),
    #         base_url=g_context().get_dict("HAT_LLM_BASE_URL"),
    #     )
    #     # 定义 AI 指令
    #     actions=["点击","输入","文本提取"]
    #
    #     #提示词  很关键 但是可能需要优化，根据你的项目你可能需要优化
    #     prompt = """
    #                               ## 目标
    #                               - 识别屏幕截图和文本中与用户描述最匹配的一个元素。
    #
    #                               ## 输出格式
    #                               ```json
    #                               {{
    #                                 "bbox": [xmin,ymin,xmax,ymax],
    #                                 "action": "用户的操作类型（{actions}）",
    #                                 "text": "提取的文本内容",
    #                                 "errors"?: "如果你无法找到，就把你的原因写在这里"
    #                               }}
    #                               ```
    #                               只能是一个json对象，不能是数组列表
    #
    #                               ## 工作流程
    #                               1. 接受用户描述的文字以及提供的截图。请注意，文本可能包含非英文字符（例如中文），这表面程序可能是非英文的。
    #                               2. 分析用户的文字内容，提取其中关于元素的描述信息。根据关于元素的描述信息，找到屏幕截图中目标元素。
    #                               3. 返回元素在截图中的 bbox 具体位置信息。
    #
    #                               ## 用户描述
    #                               {user_text}
    #                                       """
    #     # 提示词  决定了人工智能还是人工智障
    #     ai_prompt = prompt.format(
    #         user_text=kwargs["操作描述"],
    #         actions=", ".join(actions)
    #     )
    #
    #     #进行截图的操作 获取屏幕截图
    #     image_base64=self.driver.get_screenshot_as_base64()
    #     #保存到文件中，文件名用uuid生成
    #     image_path=os.path.join(os.path.dirname(__file__), f"{str(uuid.uuid4()).replace('-', '')}.png")
    #     with open(image_path, "wb") as f:
    #         f.write(base64.b64decode(image_base64))
    #
    #     #获取图片的尺寸
    #     from PIL import Image
    #     width, height = Image.open(image_path).size
    #     logger.debug(f"截图尺寸：{width}, {height} ")
    #
    #     #缩放图片 需要换算成模型所需要的尺寸
    #     min_pixels = 512 * 28 * 28
    #     max_pixels = 2048 * 28 * 28
    #     from qwen_vl_utils import smart_resize
    #     # input_height, input_width = smart_resize(height, width, min_pixels=min_pixels, max_pixels=max_pixels)
    #     input_height, input_width = smart_resize(height, width, factor=1.0, min_pixels=min_pixels,
    #                                              max_pixels=max_pixels)
    #
    #     #删除图片
    #     os.remove(image_path)
    #
    #     #图片+文字发给ai大模型
    #     completion = ai_client.chat.completions.create(
    #         model=g_context().get_dict("HAT_LLM_MODEL_NAME"),
    #         # 此处以qwen-vl-plus为例，可按需更换模型名称。模型列表：https://help.aliyun.com/zh/model-studio/getting-started/models
    #         messages=[{"role": "user", "content": [
    #             {"type": "image_url",
    #              "min_pixels": min_pixels,
    #              "max_pixels": max_pixels,
    #              "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
    #             {"type": "text", "text": ai_prompt}
    #         ]}]
    #     )
    #     logger.debug("AI执行结果：", completion.model_dump_json())
    #     ## json:
    #     # {
    #     # "bbox":[100,200,150,220] //按钮在图片上的位置
    #     # "action": "点击"  //要执行的动作
    #     # "text":"xxx"  //输入要文字
    #     # }
    #
    #     #返回结果  需要对于这个结果去进行处理  想看结果 json.loads(completion.model_dump_json())打印出来 取content
    #     ai_response = json.loads(completion.model_dump_json())['choices'][0]['message']['content']
    #     pattern = r'```json\n(.*?)```'
    #     match = re.search(pattern, ai_response, re.DOTALL)
    #     json_content = match.group(1)
    #     # 根据json数据进行后续处理
    #     result = json.loads(json_content)
    #     logger.debug(f"提取出来要处理的操作: {result}")
    #
    #     #坐标是图片的坐标换算真实的坐标
    #     bbox = result['bbox']
    #     result['bbox'] = [bbox[0] / input_width * width, bbox[1] / input_height * height, bbox[2] / input_width * width,
    #                       bbox[3] / input_height * height]
    #
    #     #取中心点
    #     if result["action"]=="点击":
    #         bbox=result['bbox']
    #         x_coordinate = (bbox[0] + bbox[2]) / 2
    #         y_coordinate = (bbox[1] + bbox[3]) / 2
    #         # 进行点击操作
    #         self.click_loacation(坐标=f"{x_coordinate},{y_coordinate}")
    #     elif result["action"]=="输入":
    #         bbox = result['bbox']
    #         x_coordinate = (bbox[0] + bbox[2]) / 2
    #         y_coordinate = (bbox[1] + bbox[3]) / 2
    #         # 进行点击操作
    #         self.input_location(坐标=f"{x_coordinate},{y_coordinate}",文本=result["text"])
    #     elif result["action"]=="文本提取":
    #         self.store_text(变量名="ai_value", 变量值=result['text'])
    #     else:
    #         raise Exception("不支持的操作")
    #     self.get_screenshot()
    #
    #
    # def AI断言(self,**kwargs):
    #     import base64, json, os, re, time, uuid
    #     from openai import OpenAI
    #     # 创建一个对象，用于执行 AI 指令  只是拿到
    #     ai_client = OpenAI(
    #         # 从全局变量中拿到密钥，暂时还没用
    #         api_key=g_context().get_dict("HAT_LLM_API_KEY"),
    #         base_url=g_context().get_dict("HAT_LLM_BASE_URL"),
    #     )
    #     # 提示词  很关键 但是可能需要优化，根据你的项目你可能需要优化
    #     prompt = """
    #                       ## 目标
    #                       - 分析用户给出的一个对于图片内容的判断，并返回你的判断结果。
    #
    #                       ## 输出格式示例：
    #                       ```json
    #                       {{
    #                         "result": "true", # 统一小写
    #                         "msg": "你的判断依据"
    #                       }}
    #                       ```
    #                       只能是一个json对象，不能是数组列表
    #
    #                       ## 工作流程
    #                       1. 接受用户描述的文字以及提供的截图。请注意，文本可能包含非英文字符（例如中文），这表面程序可能是非英文的
    #
    #
    #                       ## 用户描述
    #                       {user_text}
    #                               """
    #     # 提示词  决定了人工智能还是人工智障
    #     ai_prompt = prompt.format(
    #         user_text=kwargs["操作描述"],   #检查页面右上角我的书架旁边是否包含15574113907的账号
    #     )
    #
    #     # 进行截图的操作 获取屏幕截图
    #     image_base64 = self.driver.get_screenshot_as_base64()
    #     # 保存到文件中，文件名用uuid生成
    #     image_path = os.path.join(os.path.dirname(__file__), f"{str(uuid.uuid4()).replace('-', '')}.png")
    #     with open(image_path, "wb") as f:
    #         f.write(base64.b64decode(image_base64))
    #
    #     # 获取图片的尺寸
    #     from PIL import Image
    #     width, height = Image.open(image_path).size
    #     logger.debug(f"截图尺寸：{width}, {height} ")
    #
    #     # 缩放图片 需要换算成模型所需要的尺寸
    #     min_pixels = 512 * 28 * 28
    #     max_pixels = 2048 * 28 * 28
    #     from qwen_vl_utils import smart_resize
    #     # input_height, input_width = smart_resize(height, width, min_pixels=min_pixels, max_pixels=max_pixels)
    #     input_height, input_width = smart_resize(height, width, factor=1.0, min_pixels=min_pixels,
    #                                              max_pixels=max_pixels)
    #
    #     # 删除图片
    #     os.remove(image_path)
    #
    #     # 图片+文字发给ai大模型
    #     completion = ai_client.chat.completions.create(
    #         model=g_context().get_dict("HAT_LLM_MODEL_NAME"),
    #         # 此处以qwen-vl-plus为例，可按需更换模型名称。模型列表：https://help.aliyun.com/zh/model-studio/getting-started/models
    #         messages=[{"role": "user", "content": [
    #             {"type": "image_url",
    #              "min_pixels": min_pixels,
    #              "max_pixels": max_pixels,
    #              "image_url": {"url": f"data:image/png;base64,{image_base64}"}},
    #             {"type": "text", "text": ai_prompt}
    #         ]}]
    #     )
    #     logger.debug("AI执行结果：", completion.model_dump_json())
    #     #{
    #     # id：xxx
    #     # object："chat.completion"
    #     # created：xxx
    #     # model："qwen-vl-plus"
    #     # choices：[{xxxx}]
    #     # }
    #     ai_response = json.loads(completion.model_dump_json())['choices'][0]['message']['content']
    #     pattern = r'```json\n(.*?)```'
    #     match = re.search(pattern, ai_response, re.DOTALL)
    #     json_content = match.group(1)
    #     # 根据json数据进行后续处理
    #     result = json.loads(json_content)
    #     logger.debug(f"提取出来要处理的操作: {result}")
    #     """
    #      ```json
    #                       {{
    #                         "result": "true", # 统一小写
    #                         "msg": "你的判断依据"
    #                       }}
    #                       ```
    #     """
    #     #断言
    #     assert str(result["result"]).lower()==

    def 断言浏览器路径(self, **kwargs):
        assert EC.url_to_be(kwargs["数据内容"])(self.driver)
        self.get_screenshot()

    def image_recognition(self, **kwargs):
        print("---开始图片识别---")
        ocr = DdddOcr()
        element = self.find_element(**kwargs)
        file_name = "img.png"
        element.screenshot(file_name)
        with open(file_name, "rb") as code:
            v_img = code.read()
            result = ocr.classification(v_img)
            print("识别出来的结果为", result)
        var_name = kwargs["引用变量"]
        g_context().set_by_dict({var_name: result})

    def iframe_switch_to(self, **kwargs):
        element = self.find_element(**kwargs)
        self.driver.switch_to.frame(element)

    def iframe_to_parent_frame(self, **kwargs):
        self.driver.switch_to.parent_frame()

    def iframe_to_default_content(self, **kwargs):
        self.driver.switch_to.default_content()

    def random_six_digit_number(self, **kwargs):
        import random

        random_number = random.randint(100000, 999999)
        g_context().set_dict(kwargs["变量名"], random_number)

    def switch_to_latest_handle(self, **kwargs):
        handle = self.driver.window_handles[-1]
        self.driver.switch_to.window(handle)

    def switch_to_appoint_handle(self, **kwargs):
        index = int(kwargs["数据内容"])
        handle = self.driver.window_handles[index]
        self.driver.switch_to.window(handle)

    def ex_invoke(self, **kwargs):
        key = kwargs["key"]
        if g_context().get_dict("key_dir") is not None:
            sys.path.append(g_context().get_dict("key_dir"))
            module = __import__(key)
            class_ = getattr(module, key)
            key_func = class_(self.driver).__getattribute__(key)
            key_func(**kwargs["step_value"])
