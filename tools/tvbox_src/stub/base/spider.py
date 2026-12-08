class Spider(object):
    def __init__(self, *a, **k):
        pass

    def getCache(self, key):
        return None

    def setCache(self, key, value):
        return "ok"

    def delCache(self, key):
        return "ok"

    def init(self, extend=""):
        return True

    def getName(self):
        return "stub"
