# Построение изофот изображения Млечного пути.

from PIL import Image
import numpy as np

filename = 'mikyway1_3.png'
filename_out = 'mikyway1_5.png'
img = Image.open(filename)

# Преобразовать изображение в массив NumPy
img_array = np.array(img)

# Получить характеристики массива
height, width = img_array.shape
#print(f"Размер изображения: {width}x{height}")
#print(f"Тип данных массива: {img_array.dtype}")

# Обработка изображения
# Матрица RGB
img_array_rgb = np.zeros((height, width, 3), dtype=np.uint8) # матрица для изображения RGB
# Палитра цветов для изофот.
# Тёмные синий, красный, зелёный, фиолетовый, жёлтый, те же цвета светлые
#palette = ((50,50,110), (120,12,8), (0,120,10), (100,0,100), (100,100,4),
#           (80,125,160), (200,80,60), (30,180,70), (180,60,170), (200,200,6))
palette = ((80,125,160), (200,80,60), (30,180,70), (180,60,170), (200,200,6))

# Разделение на ступени.
# Границы ступеней для удобства указываются вручную. Число - от какого значения эта ступень.
# Соответственно, до следующего числа.

#levels = (10, 35, 60, 85, 110, 135, 160, 185, 210, 235, 256)
levels = (100, 130, 160, 190, 256)

for y in range(height):
    for x in range(width):
      # Сначала присвоим значение имеющегося цвета (одинакового по R, g, b)
      bright = img_array[y, x]
      img_array_rgb[y, x] = bright, bright, bright
      for i in range(len(levels)-1): # по ступеням
         if levels[i] <= bright < levels[i+1]:
            img_array_rgb[y, x] = palette[i]

# Преобразовать массив обратно в изображение Pillow
processed_img = Image.fromarray(img_array_rgb)
# processed_img.show() # Просмотр изображения
processed_img.save(filename_out)