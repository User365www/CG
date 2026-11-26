def parse_input_text(text):
    tokens=text.replace(","," ").split()
    if not tokens: raise ValueError("Файл пуст.")
    try: nums=[float(v) for v in tokens]
    except ValueError: raise ValueError("В файле должны быть только числа.")
    if not nums[0].is_integer() or nums[0]<0:
        raise ValueError("Первое число должно быть целым количеством отрезков.")
    n=int(nums[0]); expected=1+4*n+4
    if len(nums)!=expected:
        raise ValueError(f"Ожидалось {expected} чисел, получено {len(nums)}.")
    segments=[nums[1+4*i:5+4*i] for i in range(n)]
    window=nums[1+4*n:]
    if window[0]>=window[2] or window[1]>=window[3]:
        raise ValueError("Требуется xmin < xmax и ymin < ymax.")
    return segments,window
