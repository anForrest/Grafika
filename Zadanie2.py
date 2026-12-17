from PySide6.QtGui import (
    QColor,
    QImage,
)


# ZADANIE 2 - format PPM3 i PPM6


# pobieranie kolejnych 'słów' z tekstu
def read_next_word(text, position): # tekst czytamy bajtami (b)
        
    white_char = b" \t\r\n\v\f" 

    while position < len(text):
        if text[position] in white_char:    # pomijanie znaków białych
            position += 1
        elif text[position] == ord("#"):    # pomijanie komentarzy (od znaku #)
            newline = text.find(b"\n", position)
            position = len(text) if newline == -1 else newline + 1
        else:
            break

    # pobieranie słowa
    start = position

    while position < len(text):
        if text[position] in white_char or text[position] == ord("#"):
            break
        else:
            position += 1

    if start == position:
        raise ValueError("Nieprawidłowe dane w nagłówku pliku PPM")

    return text[start:position], position


# wczytywanie ppm - własna implementacja
def import_ppm(file_path):

    with open(file_path, "rb") as file: # read binary 
        text = file.read()

    # odczyt pól nagłówka  
    type, position = read_next_word(text, 0)
    if type not in (b"P3", b"P6"):
        raise ValueError("Nieobsługiwany format - obsługujemy tylko PPM P3/P6")

    try:
        width, position = read_next_word(text, position)
        height, position = read_next_word(text, position)
        maxval, position = read_next_word(text, position)

        width = int(width)
        height = int(height)
        maxval = int(maxval)
    except (ValueError, OverflowError):
        raise ValueError("Nieprawidłowe dane w nagłówku pliku PPM")

    # walidacja danych w nagłówku
    if width <= 0 or height <= 0:
        raise ValueError("Szerokość i wysokość muszą być większe od zera")

    if width * height > 50_000_000:
        raise ValueError("Obraz jest zbyt duży: {width}x{height}")

    if not 1 <= maxval <= 65535:
        raise ValueError("Maksymalna wartość koloru jest poza zakresem 1-65535: {maxval}")

    # odczyt pikseli
    pixel_count = width * height
    channel_count = pixel_count * 3

    image = QImage(width, height, QImage.Format.Format_RGB32)
    if image.isNull():
        raise ValueError("Nie udało się utworzyć obrazu w programie")

    if type == b"P3":
        # P3 - RGB zapisane jako liczby tekstowe
        values = []

        while len(values) < channel_count:
            try:
                word, position = read_next_word(text, position)
                value = int(word)
            except (ValueError, OverflowError):
                raise ValueError("Nieprawidłowe/Niekompletne dane pikseli P3")

            if not 0 <= value <= maxval:
                raise ValueError("Wartość piksela przekracza zakres 1-{maxval} z nagłówka PPM")

            values.append(value)

        # po pikselach mogą być jeszcze białe znaki i komentarze
        while position < len(text):
            if text[position] in b" \t\r\n\v\f":
                position += 1
            elif text[position] == ord("#"):
                newline = text.find(b"\n", position)
                position = len(text) if newline == -1 else newline + 1
            else:
                raise ValueError("Dodatkowe/Nieprawidłowe dane po pikselach w pliku PPM P3")


        # przeskalowanie odczytanych pikseli z zakresu kolorów 0–maxval do 0–255
        index = 0
        for y in range(height):
            for x in range(width):
                r, g, b = values[index:index + 3]
                index += 3

                r = (r * 255 + maxval // 2) // maxval
                g = (g * 255 + maxval // 2) // maxval
                b = (b * 255 + maxval // 2) // maxval

                image.setPixelColor(x, y, QColor(r, g, b))  # umieszczanie pikseli koloru na obrazie

    else:
        # P6 - binarny - powyżej 255 każdy kanał zajmuje 2 bajty
        bytes_per_channel = 1 if maxval < 256 else 2
        expected_size = channel_count * bytes_per_channel

        # po maxval musi wystąpić znak biały lub komentarz
        whitespace = b" \t\r\n\v\f"
        if position >= len(text) or (
            text[position] not in whitespace and text[position] != ord("#")
            ):
            raise ValueError("Brak separatora pomiędzy nagłówkiem a danymi P6")

        # obsługa separatora, białych znaków i komentarzy przed rasterem
        # rozmiar rastra pozwala odróżnić nadmiar nagłówka od danych pikseli
        while position < len(text) and len(text) - position > expected_size:
            if text[position] in whitespace:
                if text[position:position + 2] == b"\r\n":
                    position += 2
                else:
                    position += 1
            elif text[position] == ord("#"):
                newline = text.find(b"\n", position)
                if newline == -1:
                    raise ValueError("Komentarz w nagłówku P6 nie ma końca linii")
                position = newline + 1
            else:
                break

        if len(text) - position < expected_size:
            raise ValueError("Plik P6 zawiera za mało danych pikseli")

        raster = text[position:position + expected_size]
        index = 0

        for y in range(height):
            for x in range(width):
                channels = []

                for _ in range(3):
                    if bytes_per_channel == 1:
                        value = raster[index]
                        index += 1
                    else:
                        # w PPM 16-bitowe kanały są w kolejności big-endian
                        # czyli bardziej znaczący bit jest pierwszy 
                        value = (raster[index] << 8) | raster[index + 1]
                        index += 2

                    if value > maxval:
                        raise ValueError("Wartość piksela P6 przekracza maxval")

                    channels.append((value * 255 + maxval // 2) // maxval)

                image.setPixelColor(x, y, QColor(*channels))

    metadata = {
        "type": type.decode("ascii"),
        "width": width,
        "height": height,
        "maxval": maxval,
    }
    return image, metadata


# zapisywanie do ppm
def export_ppm(file_path, image, ppm_type):

    if image.isNull():
        raise ValueError("Nie ma obrazu do zapisania")

    if ppm_type not in ("P3", "P6"):
        raise ValueError("Zły format PPM - Obsługujemy tylko P3 i P6")

    width = image.width()
    height = image.height()

    # zapisujemy standardowo z maxval = 255
    header = f"{ppm_type}\n# Obraz zapisany z PaintInatora \n{width} {height} \n255 \n".encode("ascii")

    with open(file_path, "wb") as file:
        file.write(header)

        if ppm_type == "P3":
            # tekstowy zapis wartości R G B
            for y in range(height):
                row = []

                for x in range(width):
                    color = image.pixelColor(x, y)
                    row.extend((str(color.red()), str(color.green()), str(color.blue())))

                file.write((" ".join(row) + "\n").encode("ascii"))

        else:
            # binarny zapis RGB: po jednym bajcie na kanał
            row_data = bytearray()

            for y in range(height):
                for x in range(width):
                    color = image.pixelColor(x, y)
                    row_data.extend((color.red(), color.green(), color.blue()))

            file.write(row_data)



# import_image i export_image obsługujący PPM (używający powyższych funkcji) jest w Zadanie1.py
