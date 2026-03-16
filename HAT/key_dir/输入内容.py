import allure

from HAT.keywords.web_keywords import Keywords


class 输入内容(Keywords):
    @allure.step("输入内容")
    def 输入内容(self, **kwargs):
        self.show_log("输入数据显示出来", kwargs)
        eles_list = self.find_element(**kwargs)
        eles_list.send_keys(kwargs['数据内容'])
        self.get_screenshot()

