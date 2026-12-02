"""Telegram handlerlari."""

import importlib

from aiogram import Router

from . import admin, common, create, library, settings

# Routerlar aynan shu tartibda ro'yxatga olinadi:
# admin birinchi (AdminFilter), keyin umumiy buyruqlar va bekor qilish,
# so'ngra dars yaratish, kutubxona va sozlamalar.
MODULES = (admin, common, create, library, settings)


def build_routers() -> tuple[Router, ...]:
    """Yangi router nusxalarini qaytaradi.

    Bitta Router obyektini ikki marta Dispatcher ga ulash mumkin emas.
    Shuning uchun avval ishlatilgan modullar qayta yuklanadi va ulardagi
    yangi router obyektlari qaytariladi. Bu testlarda bir nechta
    Dispatcher yaratish uchun kerak.
    """
    routers: list[Router] = []
    for module in MODULES:
        router = module.router
        if router.parent_router is not None:
            router = importlib.reload(module).router
        routers.append(router)
    return tuple(routers)


__all__ = ["MODULES", "build_routers"]
