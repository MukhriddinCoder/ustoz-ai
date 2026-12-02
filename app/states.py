from aiogram.fsm.state import State, StatesGroup


class Onboarding(StatesGroup):
    name = State()
    school = State()


class NewLesson(StatesGroup):
    grade = State()
    subject = State()
    custom_subject = State()
    topic = State()
    ocr_confirm = State()
    slides = State()
    language = State()
    images = State()
    confirm = State()
    generating = State()


class SettingsFlow(StatesGroup):
    name = State()
    school = State()


class AdminFlow(StatesGroup):
    broadcast = State()
    api_key = State()
    text_model = State()
    image_model = State()
    daily_limit = State()
