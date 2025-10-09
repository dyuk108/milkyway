# Скрипт открывает последовательно все файлы каталога GAYA DR3 
# вида GaiaSource_000000-003111.csv.gz и создаёт панорамное изображение Млечного пути
# в прямоугольной проекции, а также собирает простую статистику.
# 
# Клыков Д.Ю., 2025. https://dyuk108.ru

# Начальные параметры.
directory = 'M:/catalogs/GAIA-DR3/gaia_source/' # путь к файлам каталога
lim_b = 60 # ограничение галакт. долготы
zoom = 2 # сколько пикселей на градус
width = 360 * zoom # ширина
height = 2*lim_b * zoom # высота

import os, gzip
import numpy as np
from PIL import Image

# Работа со списком файлов.
files = os.listdir(directory)
num_files = len(files) # кол-во файлов
counter = 0 # счётчик обработанных файлов

# Создаём 
# Создаем матрицу с пустыми ячейками float
img_array = np.zeros((height, width), dtype=np.float64)

for filename in files: # по файлам
    if filename[-3:] != '.gz':
        continue

    counter += 1

    counter_str = 0 # счётчик обработанных строк
    counter_str_broken = 0 # счётчик строк с неполными данными
    with gzip.open(directory + filename, 'rt') as f:
        for s in f:
            if s[0].isdigit(): # строка каталога начинается с цифры
                counter_str += 1
                list_col = s.split(',') # разделитель - запятая

                # Нас интересуют следующие столбцы.
                try:
                    l = float(list_col[112]) # галакт. долгота
                    b = float(list_col[113]) # галакт. широта
                    G = float(list_col[69]) # фотометрия в полосе G (средняя по измерениям)
                except:
                    counter_str_broken += 1
                    continue

                if b < -lim_b or b > lim_b: # за пределами карты
                    continue

                # Если нет показателся BP-RP (много у кого нет), то V = G (чтобы не терять данные)
                try:
                    bp_rp = float(list_col[86]) # цвет BP-RP
                except:
                    V = G
                else:
                    # Рассчёт видимой зв. величины, формула https://astronomy.stackexchange.com/questions/48492/how-can-i-convert-a-gaia-magnitude-g-to-johnson-v
                    V = G - (-0.0176 - 0.00686 * bp_rp - 0.1732 * bp_rp**2)
                
                # Совсем слабые и яркие отсеиваем. Интересуют звёзды, создающие свечение Млечного пути, а не отдельные звёзды.
                if V > 20 or V < 6:
                    continue

                # Считаем освещённость в люксах, создаваемой источником.
                L1 = 10 ** (-0.4 * (V + 14.2))

                # Считаем координаты на изображении. Нулевой мередиан должен проходить посередине изображения.
                l2 = l + 180 # смещаем вправо
                if l2 >= 360:
                    l2 -= 360
                x = int(l2 * zoom)
                if x < 0:
                    x = 0
                if x >= width:
                    x = width-1

                y = height - int((b + lim_b) * zoom)
                if y < 0:
                    y = 0
                if y >= height:
                    y = height-1

                # Главный момент: значение нужного пикселя увеличиваем на L1.
                img_array[y][x] += L1


                # print(l, b, G, bp_rp, V, L1)
    # print(l, b)
    print(f'Файл {filename} {counter} из {num_files}: {counter_str} строк, {counter_str_broken} битых')


# Нормализация матрицы: самое большое число пусть будет 250.
max_value = np.max(img_array)
k = 250 / max_value # коэффициент умножения для каждого значения
img_array_norm = np.zeros((height, width), dtype=np.uint8)
for i in range(height):
    for j in range(width):
        img_array_norm[i][j] = int(img_array[i][j] * k)

# Сохраняем изображение в файл
image = Image.fromarray(img_array_norm)
image.save('mikyway.png')

