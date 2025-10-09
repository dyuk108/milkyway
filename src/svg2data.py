# Скрипт читает файл SVG, в котором в редакторе Inkscape нарисованы
# изофоты в виде кривых Безье, извлекает координаты точек,
# пересчитывает их в галактические координаты и записывает в 
# файл JSON и кэшированную структуру pickle.
# 
# Клыков Д.Ю., 2025. https://dyuk108.ru

# Основная структура.
# Верхний уровень - массив словарей. Каждый словарь соответствует замкнутой кривой Безье.
curves = []

# Важно знать, какие фигуры с заливкой, а какие - отверстия в фигуре с заливкой.
# "Уровни" - ступени якости свечения, всего 4. Но нам здесь они не особо важны,
# потому что на рисунке накладываются полупрозрачные области и получается "ярче".

# Какие path принадлежат какому уровню "яркости": указаны диапазоны номеров path.
#layers = ((1, 15), (16, 35), (36, 51), (52, 59)) # слои с заливаемыми фигурами и "дырками" объединены
# Третий аргумент - уровень. Рисуемые слои - четвёртый аргумент 'fill', дырки - 'holes'.
layers = ((1, 8, 1, 'fill'), (9, 15, 1, 'holes'), (16, 29, 2, 'fill'), (30, 35, 2, 'holes'), (36, 50, 3, 'fill'), (51, 51, 3, 'holes'), (52, 59, 4, 'fill'))

# Читаем файл, выделяем оттуда все path.
paths = [] # массив строк path
f = open('images/miklyway_inkscape2.svg')
for s in f:
    s = s.strip() # в начале могут быть пробелы
    if s[:3] == 'd="':
        end = s.rfind('"')
        paths.append(s[3:end]) # добавляем в массив аргумент d команды path
f.close()

import re
# Функция для поиска в строке пар "число,число"
findxy = lambda s: re.findall(r'[0-9\.-]+,[0-9\.-]+', s)

# Преобразуем относительные координаты в path в абсолютные. То есть запишем команды не как
# m и c, а как M и C. Пересчитаем координаты.

paths2 = []
for i in range(len(paths)):
    # словарь информации для каждой кривой
    path_dict = {}

    # выделяем часть "m"
    end = paths[i].find('c')
    part_m = paths[i][:end].strip()
    matches = findxy(part_m) # выделяем пары чисел
    # Абсолютные координаты, относительно которых считается остальное.
    x, y = map(float, matches[0].split(','))
    path_dict['M_x'] = [x] # Массив координат x
    path_dict['M_y'] = [y] # Массив координат y
    
    # Остальные в этой части - относительные (если есть).
    for i in range(1, len(matches)):
        dx, dy = map(float, matches[i].split(','))
        x += dx
        y += dy
        path_dict['M_x'].append(x)
        path_dict['M_y'].append(y)
    
    # Работаем с остальной частью. Там есть части с относительными координатами "с"
    # и абсолютными "С".
    path_dict['C_x'] = []
    path_dict['C_y'] = []
    part_c = paths[i][end:].strip()
    matches = re.split(r'[Cc]', part_c[2:-2]) # разделяем по букве С (маленькой или большой)

    # Мы знаем, что начинаем с маленькой. Если более одной части, они идут поочерёдно.
    for i in range(len(matches)): # по частям части "с"
        points = matches[i].strip().split() # выделяем пару координат для каждой точки
        for j in range(len(points)): # по точкам
            x1, y1 = map(float, points[j].split(','))
            # Чётные части - маленькая c, нечётные - большая C
            if i % 2 == 0: # относительные координаты - прибавляем к предыдущим
                # Но есть нюанс: каждая часть кривой Безье описывается тремя числами.
                # И пересчитывать нужно разом всю тройку от одной исходной точки.
                if j % 3 == 0: # первое число из тройки
                    # запишем координаты, относительно которых в тройке считается смещение
                    x_base = x
                    y_base = y
                x = x_base + x1
                y = y_base + y1
                # Последняя точка из тройки - куда придёт дуга. Эти значения x и y понадобятся для дальнейшего счёта.
            else: # абсолютные - просто присваиваем
                x = x1
                y = y1
            path_dict['C_x'].append(x)
            path_dict['C_y'].append(y)

    paths2.append(path_dict) # Добавляем в список кривых.

# Коррекция линии стыка на 180-м меридиане.
# Две точки на левом крае карты.
paths2[0]['M_x'][0] = 0.
paths2[0]['C_x'][0] = 0.
paths2[0]['C_x'][-1] = 0.

# Две точки на правом крае карты.
paths2[1]['M_x'][0] = 720.
paths2[1]['C_x'][0] = 720.
paths2[1]['M_x'][1] = 720.
paths2[1]['C_x'][-1] = 720.
paths2[1]['C_x'][-2] = 720.

# Берём y-ки с левых точек и присваваем правым. Чтобы стык был идеальным.
y_beg1 = paths2[1]['C_y'][3]
y_beg2 = paths2[1]['M_y'][0]
paths2[0]['M_y'][0] = y_beg2
paths2[0]['C_y'][0] = y_beg2
paths2[0]['C_y'][-1] = y_beg1
paths2[0]['C_y'][-2] = y_beg1

# -----------------------------------------------------
# Пересчёт в галактические и экваториальные координаты.
# -----------------------------------------------------
from astropy import units as u
from astropy.coordinates import SkyCoord
for i in range(len(paths2)):
    # Галактические координаты легко пересчитываются из компьютерных. 
    # Не забыть, что 360 градусов - это x = 720.
    x2l = lambda x: x/2+180 if x < 360 else x/2-180
    paths2[i]['M_l'] = [x2l(x) for x in paths2[i]['M_x']]
    paths2[i]['C_l'] = [x2l(x) for x in paths2[i]['C_x']]

    y2b = lambda y: 60 - y/2
    paths2[i]['M_b'] = [y2b(y) for y in paths2[i]['M_y']]
    paths2[i]['C_b'] = [y2b(y) for y in paths2[i]['C_y']]

    # Экваториальные координаты из галактических.
    coord = SkyCoord(l=paths2[i]['M_l']*u.degree, b=paths2[i]['M_b']*u.degree, frame='galactic')
    coord_eq = coord.transform_to('icrs')
    paths2[i]['M_ra'] = list(coord_eq.ra.degree)
    paths2[i]['M_dec'] = list(coord_eq.dec.degree)

    coord = SkyCoord(l=paths2[i]['C_l']*u.degree, b=paths2[i]['C_b']*u.degree, frame='galactic')
    coord_eq = coord.transform_to('icrs')
    paths2[i]['C_ra'] = list(coord_eq.ra.degree)
    paths2[i]['C_dec'] = list(coord_eq.dec.degree)

# Создание верхнего уровня для сохраняемой структуры.
data = [] # каждый уровень - массив кривых
for layer in layers: # по слоям
    layer_dict = {'level': layer[2], 'type': layer[3]}
    layer_dict['paths'] = paths2[layer[0]-1 : layer[1]] # paths - массив кривых к этому слою
    data.append(layer_dict) # добавляем в окончательную структуру

# Сохранение в JSON и pickle.
import json, pickle
with open('milkyway.json', 'w') as file:
    json.dump(data, file)

with open('milkyway.pickle', 'wb') as f:
    pickle.dump(data, f)


# ------------------------------------------
# Сохраняем абсолютные координаты x,y в SVG.
# ------------------------------------------

width = 720
height = 240
color = "#B2CCE6"
fill_opacity = 0.2

# Функция выдаёт кривую (строку) по данным.
def get_path(path):
        curve = 'M '
        for j in range(len(path['M_x'])): # по точкам
            curve += f'{(width - path['M_x'][j]):.3f},{path['M_y'][j]:.3f} '

        curve += 'C '
        for j in range(len(path['C_x'])): # по точкам
            curve += f'{(width - path['C_x'][j]):.3f},{path['C_y'][j]:.3f} '
        curve += 'Z'
        return curve

svg = f'''<svg version="1.1" baseProfile="full" width="{width}" height="{height}" xmlns="http://www.w3.org/2000/svg">\n'''
svg += f'<rect x="0" y="0" width="{width}" height="{height}" stroke="none" fill="#104070"/>\n' # фон
svg += f'<line x1="0" x2="{width}" y1="{height//2}" y2="{height//2}" stroke-width="1" stroke="#336699"/>\n' # экватор
svg += f'<line x1="{width//2}" x2="{width//2}" y1="0" y2="{height}" stroke-width="1" stroke="#336699"/>\n' # нулевой меридиан
svg += '<g id="milkyway" stroke="none" >\n'

# Используем структуру data
for layer in data:
    if layer['type'] == 'fill': # видимый слой
        svg += f'<path fill="{color}" fill-opacity="{fill_opacity}" mask="url(#holes{layer['level']})" d="\n'
    else: # дырка
        svg += f'<mask id="holes{layer['level']}">\n'
        svg += f'<rect x="0" y="0" width="{width}" height="{height}" fill="white"/>\n' # белый фон маски
        svg += f'<path fill="black" d="\n' # чёрные дыры

    # команды параметра d = "..."
    for path in layer['paths']:
        svg += get_path(path) + '\n'

    svg += '"/>\n'
    if layer['type'] == 'holes': # дырка
        svg += '</mask>\n'
    
svg += '</g>\n' # конец всей группы id="milkyway"


# for i in range(len(layers)): # По группам ("слоям")
    
#     svg += f'<path fill-rule="evenodd" d="\n' # каждый уровень - один path, несколько замкнутых кривых Безье
#     for n in range(layers[i][0]-1, layers[i][1]): # по кривым Безье
#         curve = 'M '
#         for j in range(len(paths2[n]['M_x'])): # по точкам
#             curve += f'{(720-paths2[n]['M_x'][j]):.3f},{paths2[n]['M_y'][j]:.3f} '

#         curve += 'C '
#         for j in range(len(paths2[n]['C_x'])): # по точкам
#             curve += f'{(720-paths2[n]['C_x'][j]):.3f},{paths2[n]['C_y'][j]:.3f} '
#         curve += 'Z'

#         svg += curve + '\n'
#     svg += '"/>\n'
    
# svg += '</g>\n' # конец всей группы id="milkyway"

svg += '</svg>' # завершающий тег
filename = 'milkyway_gen.svg'
f = open(filename, 'w')
f.write(svg)
f.close()
