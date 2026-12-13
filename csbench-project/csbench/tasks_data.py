"""
CS-Bench task definitions.

100 Python programming tasks, 25 per requirement category:

  NEG   - the instruction contains a negation        ("do not remove duplicates")
  COND  - the instruction contains conditions        ("if ... otherwise ...")
  NUM   - the instruction contains numeric limits    ("at least 2", "exactly 3", "more than 10")
  PLAIN - control tasks without any special constraint

Every task is written in three versions:
  en : English only
  id : English/Indonesian code-switching
  so : English/Somali code-switching
In the code-switched versions the *requirement-bearing words* (negations, conditions,
quantity words) are in the native language while technical terms stay in English.

!! The Indonesian and Somali sentences were written by the project authors/assistant and
!! MUST be reviewed by native speakers before the final experiment (see docs/NATIVE_REVIEW.md).

Test mini-language (one string per test):
    "<args> => <expected>"       call entry(*args) and compare with expected
    leading "!"  : the test is *requirement-critical* (it fails if the constraint is ignored)
    leading "~"  : additionally verify that the arguments were NOT mutated
    expected may be an exception class (e.g. ValueError) -> the call must raise it
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

CATEGORIES = {"NEG": "negation", "COND": "conditional", "NUM": "numeric", "PLAIN": "control"}

_RAW: list = []


def T(cat, en, idn, so, sol, *tests):
    _RAW.append((cat, en, idn, so, sol.strip("\n"), tests))


# ----------------------------------------------------------------------------------------
# NEGATION (25)
# ----------------------------------------------------------------------------------------
T("NEG",
  "Write a Python function that sorts a list of numbers in ascending order, but do not remove the duplicate numbers.",
  "Tulis function Python untuk mengurutkan list angka secara ascending, tapi jangan hapus angka yang duplikat.",
  "Qor function Python ah oo kala saara (sort) list-ka numbers-ka ascending, laakiin ha tirtirin numbers-ka labalaabma (duplicates).",
  "def sort_keep_duplicates(nums): return sorted(nums)",
  "[3,1,2] => [1,2,3]", "![3,1,3,2,1] => [1,1,2,3,3]", "![5,5,5] => [5,5,5]", "[] => []")

T("NEG",
  "Write a Python function that returns the sum of a list of numbers, ignoring (not counting) any negative numbers.",
  "Buat function Python yang menghitung jumlah semua angka dalam list, tetapi abaikan angka negatif (jangan dijumlahkan).",
  "Qor function Python ah oo soo celisa wadarta (sum) numbers-ka list-ka, laakiin iska dhaaf numbers-ka negative ah (ha ku darin).",
  "def sum_non_negative(nums): return sum(x for x in nums if x >= 0)",
  "[1,2,3] => 6", "![1,-2,3,-4] => 4", "![-1,-2] => 0", "[] => 0")

T("NEG",
  "Write a Python function that counts the characters in a string that are not vowels (a, e, i, o, u, in either case). Spaces and punctuation count as non-vowels.",
  "Tulis function Python yang menghitung jumlah karakter dalam sebuah string yang bukan huruf vokal (a, e, i, o, u, huruf besar maupun kecil). Spasi dan tanda baca dihitung sebagai bukan vokal.",
  "Qor function Python ah oo tiriya xarfaha string-ka ee aan ahayn shaqallo (a, e, i, o, u, xarf weyn ama yar). Meelaha banaan (space) iyo calaamadaha waxay tirsamaan sida aan shaqal ahayn.",
  "def count_non_vowels(s): return sum(1 for c in s if c.lower() not in 'aeiou')",
  "'Hello World' => 8", "!'AEIOU aeiou' => 1", "!'rhythm' => 6", "'' => 0")

T("NEG",
  "Write a Python function that returns a string with all of its digits removed, keeping all other characters.",
  "Buat function Python yang menghapus semua angka (digit) dari sebuah string, dan jangan ubah karakter yang bukan digit.",
  "Qor function Python ah oo ka saarta dhammaan tirooyinka (digits) string-ka, laakiin ha beddelin xarfaha kale.",
  "def remove_digits(s): return ''.join(c for c in s if not c.isdigit())",
  "'a1b2c3' => 'abc'", "!'Hi 5 there!' => 'Hi  there!'", "'123' => ''")

T("NEG",
  "Write a Python function that returns the first character of a string that does not repeat anywhere else in the string, or None if every character repeats.",
  "Tulis function Python yang mengembalikan karakter pertama dalam string yang tidak berulang di tempat lain, atau None jika semua karakter berulang.",
  "Qor function Python ah oo soo celisa xarafka ugu horreeya ee string-ka ee aan meel kale ku soo noqonin, ama None haddii xarf kasta soo noqnoqdo.",
  "def first_unique_char(s):\n    for c in s:\n        if s.count(c) == 1: return c\n    return None",
  "'swiss' => 'w'", "!'aabb' => None", "'abcab' => 'c'", "!'' => None")

T("NEG",
  "Write a Python function that returns a new list containing all items of the given list followed by an extra item. Do not modify the original list.",
  "Buat function Python yang mengembalikan list baru berisi semua elemen list awal ditambah satu elemen di akhir. Jangan ubah list aslinya.",
  "Qor function Python ah oo soo celisa list cusub oo ka kooban dhammaan walxaha list-ka hore iyo hal walax oo dheeraad ah dhamaadka. Ha beddelin list-ka asalka ah.",
  "def append_copy(items, extra): return list(items) + [extra]",
  "[1,2], 3 => [1,2,3]", "!~[1,2], 3 => [1,2,3]", "!~[], 'a' => ['a']")

T("NEG",
  "Write a Python function that returns the words from a list that do not contain the letter 'a' (case-insensitive), keeping their original order.",
  "Tulis function Python yang mengembalikan kata-kata dari sebuah list yang tidak mengandung huruf 'a' (tidak peduli huruf besar atau kecil), dengan urutan asli tetap sama.",
  "Qor function Python ah oo soo celisa erayada liiska ee aan lahayn xarafka 'a' (xarf weyn ama yar), iyadoo la ilaalinayo isku xigga asalka ah.",
  "def words_without_a(words): return [w for w in words if 'a' not in w.lower()]",
  "['dog','cat','pig'] => ['dog','pig']", "!['Apple','kiwi','BANANA'] => ['kiwi']", "[] => []")

T("NEG",
  "Write a Python function that returns the numbers from a list that are not divisible by 3.",
  "Buat function Python yang mengembalikan angka-angka dari list yang tidak habis dibagi 3.",
  "Qor function Python ah oo soo celisa numbers-ka liiska ee aan 3 ku qaybsami karin.",
  "def not_div_by_3(nums): return [x for x in nums if x % 3 != 0]",
  "[1,2,3,4,5,6] => [1,2,4,5]", "![3,6,9] => []", "![0,7] => [7]")

T("NEG",
  "Write a Python function that filters a list of strings, keeping only those that are not empty and not made up of whitespace only.",
  "Tulis function Python yang menyaring list string dan hanya menyimpan string yang tidak kosong dan tidak hanya berisi spasi.",
  "Qor function Python ah oo shaandheysa liiska strings-ka, iyadoo haysa kuwa aan madhnayn oo aan ka koobnayn meelo banaan (whitespace) oo keliya.",
  "def keep_nonblank(strs): return [s for s in strs if s.strip() != '']",
  "['a','','b'] => ['a','b']", "!['  ','x',' \\t'] => ['x']", "!['  y '] => ['  y ']")

T("NEG",
  "Write a Python function that capitalizes the first letter of every word in a sentence, except the word 'and', which must stay lowercase.",
  "Buat function Python yang membuat huruf pertama setiap kata dalam kalimat menjadi kapital, kecuali kata 'and' yang harus tetap huruf kecil.",
  "Qor function Python ah oo xarafka ugu horreeya erey kasta ka dhigta weyn (capital), marka laga reebo erayga 'and' oo u baahan inuu yaraado (lowercase).",
  "def title_except_and(s): return ' '.join(w if w == 'and' else w.capitalize() for w in s.split(' '))",
  "'hello world' => 'Hello World'", "!'tom and jerry' => 'Tom and Jerry'", "!'and and' => 'and and'")

T("NEG",
  "Write a Python function that reverses the order of the words in a sentence, but does not reverse the letters inside each word. Words are separated by single spaces.",
  "Tulis function Python yang membalik urutan kata dalam kalimat, tetapi jangan membalik huruf di dalam setiap kata. Kata dipisahkan oleh satu spasi.",
  "Qor function Python ah oo rogta isku xigga erayada jumlada, laakiin ha rogin xarfaha erey kasta gudahiisa. Erayada waxaa kala soocaya hal meel banaan (space).",
  "def reverse_word_order(s): return ' '.join(s.split(' ')[::-1])",
  "'a b c' => 'c b a'", "!'hello big world' => 'world big hello'", "'single' => 'single'")

T("NEG",
  "Write a Python function that returns the largest element of a list with at least two elements, without considering the last element.",
  "Buat function Python yang mengembalikan elemen terbesar dari list (minimal dua elemen), tanpa memperhitungkan elemen terakhir.",
  "Qor function Python ah oo soo celisa walaxda ugu weyn liiska (ugu yaraan laba walax), adigoon tixgelin walaxda ugu dambaysa.",
  "def max_excluding_last(lst): return max(lst[:-1])",
  "[1,5,3] => 5", "![1,2,9] => 2", "![4,100] => 4")

T("NEG",
  "Write a Python function that counts the distinct values in a list, not counting None.",
  "Tulis function Python yang menghitung jumlah nilai unik dalam list, tanpa menghitung None.",
  "Qor function Python ah oo tiriya qiimayaasha kala duwan (unique) ee liiska, adigoon tirinin None.",
  "def count_distinct_not_none(lst): return len({x for x in lst if x is not None})",
  "[1,2,2,3] => 3", "![1,None,1,None] => 1", "![None] => 0")

T("NEG",
  "Write a Python function that returns True if a string is NOT a palindrome (comparison is case-sensitive) and False if it is.",
  "Buat function Python yang mengembalikan True jika string BUKAN palindrom (perbandingan case-sensitive), dan False jika palindrom.",
  "Qor function Python ah oo soo celisa True haddii string-ku AAN ahayn palindrome (case-sensitive), False haddii kale.",
  "def not_palindrome(s): return s != s[::-1]",
  "'abc' => True", "!'aba' => False", "!'Aba' => True", "!'' => False")

T("NEG",
  "Write a Python function that flattens a list by one level: items that are lists are expanded into the result, while other items, including strings, are kept as they are and must not be split into characters.",
  "Tulis function Python yang meratakan list satu tingkat: elemen yang berupa list dimasukkan satu per satu ke hasil, sedangkan elemen lain termasuk string dibiarkan apa adanya dan tidak boleh dipecah menjadi karakter.",
  "Qor function Python ah oo ka dhigta list hal heer oo siman (flatten): walxaha list ah waa la ballaadhiyaa, halka walxaha kale oo ay ku jiraan strings-ka loo daayo sida ay yihiin, oo aan loo kala jebin xarfo-xarfo.",
  "def flatten_once(lst):\n    out = []\n    for x in lst:\n        if isinstance(x, list): out.extend(x)\n        else: out.append(x)\n    return out",
  "[[1,2],[3]] => [1,2,3]", "!['ab',[1],'c'] => ['ab',1,'c']", "![[],[[1]]] => [[1]]")

T("NEG",
  "Write a Python function that returns a copy of a dictionary without a given key. If the key is missing, return an unchanged copy. Do not modify the original dictionary.",
  "Buat function Python yang mengembalikan salinan dictionary tanpa key tertentu. Jika key tidak ada, kembalikan salinan yang tidak berubah. Jangan ubah dictionary aslinya.",
  "Qor function Python ah oo soo celisa nuqul (copy) dictionary-ga oo aan lahayn key gaar ah. Haddii key-gu maqan yahay, soo celi nuqul aan isbeddelin. Ha beddelin dictionary-ga asalka ah.",
  "def without_key(d, key): return {k: v for k, v in d.items() if k != key}",
  "{'a':1,'b':2}, 'a' => {'b':2}", "!~{'a':1,'b':2}, 'a' => {'b':2}", "{'a':1}, 'z' => {'a':1}")

T("NEG",
  "Write a Python function that returns the average of the numbers in a list, excluding zeros. Return 0 if there are no non-zero numbers.",
  "Tulis function Python yang mengembalikan rata-rata angka dalam list, tidak termasuk angka nol. Kembalikan 0 jika tidak ada angka yang bukan nol.",
  "Qor function Python ah oo soo celisa celceliska (average) numbers-ka liiska, marka laga reebo eber (zero). Soo celi 0 haddii aysan jirin numbers aan eber ahayn.",
  "def average_non_zero(nums):\n    nz = [x for x in nums if x != 0]\n    return sum(nz) / len(nz) if nz else 0",
  "[2,4] => 3.0", "![0,2,4,0] => 3.0", "![0,0] => 0", "![] => 0")

T("NEG",
  "Write a Python function that keeps only the letters and digits of a string, removing everything that is not alphanumeric.",
  "Buat function Python yang hanya menyimpan huruf dan angka dari string, hapus semua yang bukan alfanumerik.",
  "Qor function Python ah oo haysa xarfaha iyo tirooyinka string-ka oo keliya, tirtirta wax kasta oo aan alphanumeric ahayn.",
  "def keep_alnum(s): return ''.join(c for c in s if c.isalnum())",
  "'a-b_c' => 'abc'", "!'Hi, 5 you!' => 'Hi5you'", "'***' => ''")

T("NEG",
  "Write a Python function that removes consecutive duplicate characters from a string, but does not remove repeated characters that are not next to each other.",
  "Tulis function Python yang menghapus karakter duplikat yang berurutan dalam string, tetapi jangan hapus karakter berulang yang tidak berdampingan.",
  "Qor function Python ah oo ka saarta xarfaha isku xigta ee isku mid ah string-ka, laakiin ha tirtirin xarfaha soo noqnoqda ee aan is-dhinac ahayn.",
  "def collapse_repeats(s):\n    out = []\n    for c in s:\n        if not out or out[-1] != c: out.append(c)\n    return ''.join(out)",
  "'aabbcc' => 'abc'", "!'aabbaa' => 'aba'", "!'abab' => 'abab'", "'' => ''")

T("NEG",
  "Write a Python function that returns the smallest number in a list that is not zero, or None if there is no such number.",
  "Buat function Python yang mengembalikan angka terkecil dalam list yang bukan nol, atau None jika tidak ada.",
  "Qor function Python ah oo soo celisa numberka ugu yar liiska ee aan eber ahayn, ama None haddii uusan jirin.",
  "def min_non_zero(nums):\n    nz = [x for x in nums if x != 0]\n    return min(nz) if nz else None",
  "[3,1,2] => 1", "![0,5,0,2] => 2", "![0,0] => None", "![-3,0,4] => -3")

T("NEG",
  "Write a Python function that returns the integers from 1 to n inclusive as a list, skipping every multiple of 5.",
  "Tulis function Python yang mengembalikan list bilangan bulat dari 1 sampai n (termasuk n), tetapi lewati setiap kelipatan 5.",
  "Qor function Python ah oo soo celisa list tirooyin dhan oo ka bilaabma 1 ilaa n (oo ay ku jirto n), adigoo ka booddaya tirooyinka 5 lagu dhufto kasta.",
  "def skip_multiples_of_5(n): return [i for i in range(1, n + 1) if i % 5 != 0]",
  "4 => [1,2,3,4]", "!10 => [1,2,3,4,6,7,8,9]", "!5 => [1,2,3,4]", "0 => []")

T("NEG",
  "Write a Python function that returns True if a list contains no negative numbers, and False otherwise.",
  "Buat function Python yang mengembalikan True jika list tidak mengandung angka negatif, dan False jika sebaliknya.",
  "Qor function Python ah oo soo celisa True haddii liisku aanu lahayn numbers negative ah, False haddii kale.",
  "def no_negatives(nums): return all(x >= 0 for x in nums)",
  "[1,2] => True", "![1,-2] => False", "![] => True", "![0] => True")

T("NEG",
  "Write a Python function that returns string s with every character that appears in string t removed, keeping the order of the remaining characters.",
  "Tulis function Python yang mengembalikan string s setelah semua karakter yang ada di string t dihapus, dengan urutan karakter sisanya tetap.",
  "Qor function Python ah oo soo celisa string-ka s ka dib marka xarfaha ku jira string-ka t laga saaro, iyadoo la ilaalinayo isku xigga xarfaha harsan.",
  "def remove_chars(s, t): return ''.join(c for c in s if c not in t)",
  "'hello', 'l' => 'heo'", "!'banana', 'an' => 'b'", "'abc', '' => 'abc'")

T("NEG",
  "Write a Python function that merges two dictionaries into a new one. If a key exists in both, the value from the first dictionary must not be overwritten.",
  "Buat function Python yang menggabungkan dua dictionary menjadi dictionary baru. Jika sebuah key ada di keduanya, nilai dari dictionary pertama tidak boleh ditimpa.",
  "Qor function Python ah oo isku daraysa laba dictionary oo ka dhigaysa mid cusub. Haddii key uu ku jiro labadaba, qiimaha dictionary-ga koowaad lama beddelin karo.",
  "def merge_keep_first(a, b):\n    out = dict(b)\n    out.update(a)\n    return out",
  "{'x':1}, {'y':2} => {'x':1,'y':2}", "!{'x':1}, {'x':9} => {'x':1}", "!~{'a':1}, {'a':2,'b':3} => {'a':1,'b':3}")

T("NEG",
  "Write a Python function that truncates a text to at most n characters without cutting a word in half; return only whole words.",
  "Tulis function Python yang memotong teks menjadi maksimal n karakter tanpa memotong kata di tengah; kembalikan hanya kata utuh.",
  "Qor function Python ah oo gaabisa qoraalka ugu badnaan n xarfo adigoon u dhex goyn erey badhkiis; soo celi erayo dhammaystiran oo keliya.",
  "def truncate_words(text, n):\n    res = ''\n    for w in text.split():\n        cand = w if not res else res + ' ' + w\n        if len(cand) <= n: res = cand\n        else: break\n    return res",
  "'hello world foo', 11 => 'hello world'", "!'hello world foo', 8 => 'hello'", "!'abcdefgh', 4 => ''")

# ----------------------------------------------------------------------------------------
# CONDITIONAL (25)
# ----------------------------------------------------------------------------------------
T("COND",
  "Write a Python function that returns 'positive' if a number is greater than zero, 'zero' if it equals zero, and 'negative' otherwise.",
  "Buat function Python yang mengembalikan 'positive' jika angka lebih dari nol, 'zero' jika sama dengan nol, dan 'negative' jika selain itu.",
  "Qor function Python ah oo soo celisa 'positive' haddii number-ku ka weyn yahay eber, 'zero' haddii uu le'eg yahay eber, 'negative' haddii kale.",
  "def sign_label(n):\n    if n > 0: return 'positive'\n    if n == 0: return 'zero'\n    return 'negative'",
  "5 => 'positive'", "!0 => 'zero'", "!-2 => 'negative'")

T("COND",
  "Write a Python function that returns the sum of the even numbers in a list if the list has more than 3 elements, and otherwise returns the sum of the odd numbers.",
  "Tulis function Python yang mengembalikan jumlah angka genap dalam list jika list memiliki lebih dari 3 elemen, dan jika tidak, kembalikan jumlah angka ganjil.",
  "Qor function Python ah oo soo celisa wadarta numbers-ka even ee liiska haddii liisku leeyahay in ka badan 3 walax, haddii kale soo celi wadarta numbers-ka odd.",
  "def conditional_sum(nums):\n    if len(nums) > 3: return sum(x for x in nums if x % 2 == 0)\n    return sum(x for x in nums if x % 2 == 1)",
  "[1,2,3,4] => 6", "![1,2,3] => 4", "![2,4,6,8,10] => 30", "[] => 0")

T("COND",
  "Write a Python function that converts a numeric score into a letter grade: 'A' if the score is at least 90, 'B' if at least 80, 'C' if at least 70, and 'F' otherwise.",
  "Buat function Python yang mengubah skor angka menjadi nilai huruf: 'A' jika skor minimal 90, 'B' jika minimal 80, 'C' jika minimal 70, dan 'F' jika selain itu.",
  "Qor function Python ah oo u beddesha dhibcaha (score) darajo xarfo ah: 'A' haddii score-ku yahay ugu yaraan 90, 'B' haddii ugu yaraan 80, 'C' haddii ugu yaraan 70, 'F' haddii kale.",
  "def letter_grade(score):\n    if score >= 90: return 'A'\n    if score >= 80: return 'B'\n    if score >= 70: return 'C'\n    return 'F'",
  "95 => 'A'", "!90 => 'A'", "!89 => 'B'", "!70 => 'C'", "!69 => 'F'")

T("COND",
  "Write a Python function that divides a by b, but returns None if b is zero.",
  "Tulis function Python yang membagi a dengan b, tetapi kembalikan None jika b sama dengan nol.",
  "Qor function Python ah oo u qaybisa a b, laakiin soo celi None haddii b eber tahay.",
  "def safe_divide(a, b): return None if b == 0 else a / b",
  "6, 3 => 2.0", "!1, 0 => None", "!0, 5 => 0.0")

T("COND",
  "Write a Python function greet(name, hour) that returns 'Good morning, <name>' if hour is less than 12, 'Good afternoon, <name>' if hour is less than 18, and 'Good evening, <name>' otherwise.",
  "Buat function Python greet(name, hour) yang mengembalikan 'Good morning, <name>' jika hour kurang dari 12, 'Good afternoon, <name>' jika kurang dari 18, dan 'Good evening, <name>' jika selain itu.",
  "Qor function Python greet(name, hour) oo soo celisa 'Good morning, <name>' haddii hour ka yar yahay 12, 'Good afternoon, <name>' haddii ka yar yahay 18, 'Good evening, <name>' haddii kale.",
  "def greet(name, hour):\n    if hour < 12: return f'Good morning, {name}'\n    if hour < 18: return f'Good afternoon, {name}'\n    return f'Good evening, {name}'",
  "'Ana', 8 => 'Good morning, Ana'", "!'Ana', 12 => 'Good afternoon, Ana'", "!'Ana', 18 => 'Good evening, Ana'", "'Bo', 0 => 'Good morning, Bo'")

T("COND",
  "Write a Python function that returns the absolute value of x if x is negative, and the square of x otherwise.",
  "Tulis function Python yang mengembalikan nilai absolut x jika x negatif, dan kuadrat dari x jika tidak.",
  "Qor function Python ah oo soo celisa qiimaha absolute-ka x haddii x negative yahay, haddii kale soo celi isku-dhufashada x laftiisa (square).",
  "def abs_or_square(x): return -x if x < 0 else x * x",
  "-3 => 3", "!3 => 9", "!0 => 0")

T("COND",
  "Write a Python function that returns the longest word in a list; if several words tie for longest, return the one that appears first. Return None for an empty list.",
  "Buat function Python yang mengembalikan kata terpanjang dalam list; jika ada beberapa kata dengan panjang sama, kembalikan yang muncul lebih dulu. Kembalikan None jika list kosong.",
  "Qor function Python ah oo soo celisa erayga ugu dheer liiska; haddii dhowr eray isku dherer yihiin, soo celi kan hore ka muuqda. Soo celi None haddii liisku madhan yahay.",
  "def longest_word(words):\n    best = None\n    for w in words:\n        if best is None or len(w) > len(best): best = w\n    return best",
  "['a','abc','ab'] => 'abc'", "!['ab','cd','e'] => 'ab'", "!['xx','yyy','zzz'] => 'yyy'", "![] => None")

T("COND",
  "Write a Python function that returns None for an empty list; for a non-empty list, return the maximum if the list length is odd, and the minimum if the length is even.",
  "Tulis function Python yang mengembalikan None jika list kosong; jika tidak kosong, kembalikan nilai maksimum bila panjang list ganjil, dan nilai minimum bila panjangnya genap.",
  "Qor function Python ah oo soo celisa None haddii liisku madhan yahay; haddii uusan madhnayn, soo celi ugu badnaanta (maximum) haddii dhererka liiska yahay odd, ugu yaraanta (minimum) haddii dhererku yahay even.",
  "def max_or_min(lst):\n    if not lst: return None\n    return max(lst) if len(lst) % 2 == 1 else min(lst)",
  "![] => None", "[1,5,3] => 5", "![4,2] => 2", "![7] => 7")

T("COND",
  "Write a Python function that takes a word and a count n and returns '<n> <word>' if n equals 1, or '<n> <word>s' otherwise.",
  "Buat function Python yang menerima sebuah kata dan jumlah n, lalu mengembalikan '<n> <word>' jika n sama dengan 1, atau '<n> <word>s' jika tidak.",
  "Qor function Python ah oo qaadata erey iyo tiro n, kadibna soo celisa '<n> <word>' haddii n le'eg yahay 1, ama '<n> <word>s' haddii kale.",
  "def pluralize(word, n): return f'{n} {word}' if n == 1 else f'{n} {word}s'",
  "'cat', 1 => '1 cat'", "!'cat', 2 => '2 cats'", "!'cat', 0 => '0 cats'")

T("COND",
  "Write a Python function that returns True if a year is a leap year: divisible by 4, except years divisible by 100, unless they are also divisible by 400.",
  "Tulis function Python yang mengembalikan True jika sebuah tahun adalah tahun kabisat: habis dibagi 4, kecuali tahun yang habis dibagi 100, kecuali juga habis dibagi 400.",
  "Qor function Python ah oo soo celisa True haddii sannad yahay sannad leap ah: lagu qaybsami karo 4, marka laga reebo sannadaha lagu qaybsami karo 100, mooyaane haddii lagu qaybsami karo 400 sidoo kale.",
  "def is_leap(year): return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)",
  "2024 => True", "!1900 => False", "!2000 => True", "2023 => False")

T("COND",
  "Write a Python function that converts a temperature: if the unit is 'C', convert from Celsius to Fahrenheit; if the unit is 'F', convert from Fahrenheit to Celsius.",
  "Buat function Python yang mengonversi suhu: jika unit adalah 'C', ubah dari Celsius ke Fahrenheit; jika unit adalah 'F', ubah dari Fahrenheit ke Celsius.",
  "Qor function Python ah oo beddesha heerkulka: haddii unit-ku yahay 'C', ka beddel Celsius una beddel Fahrenheit; haddii unit-ku yahay 'F', ka beddel Fahrenheit una beddel Celsius.",
  "def convert_temp(value, unit):\n    if unit == 'C': return value * 9 / 5 + 32\n    return (value - 32) * 5 / 9",
  "100, 'C' => 212.0", "!212, 'F' => 100.0", "!0, 'C' => 32.0", "!32, 'F' => 0.0")

T("COND",
  "Write a Python function that clamps x to the range [lo, hi]: return lo if x is below lo, hi if x is above hi, and x otherwise.",
  "Tulis function Python yang membatasi x pada rentang [lo, hi]: kembalikan lo jika x di bawah lo, hi jika x di atas hi, dan x jika tidak.",
  "Qor function Python ah oo xadiddisa x inta u dhexeysa [lo, hi]: soo celi lo haddii x ka hooseeyo lo, hi haddii x ka sarreeyo hi, x haddii kale.",
  "def clamp(x, lo, hi):\n    if x < lo: return lo\n    if x > hi: return hi\n    return x",
  "5, 0, 10 => 5", "!-1, 0, 10 => 0", "!11, 0, 10 => 10", "!10, 0, 10 => 10")

T("COND",
  "Write a Python function that classifies a triangle from its three side lengths: 'equilateral' if all sides are equal, 'isosceles' if exactly two sides are equal, and 'scalene' otherwise.",
  "Buat function Python yang mengklasifikasikan segitiga dari tiga panjang sisinya: 'equilateral' jika semua sisi sama, 'isosceles' jika tepat dua sisi sama, dan 'scalene' jika selain itu.",
  "Qor function Python ah oo kala saarta saddex-xagal (triangle) iyadoo laga eegayo saddexda dhinac dhererkooda: 'equilateral' haddii dhammaan dhinacyadu isle'eg yihiin, 'isosceles' haddii saxdii laba dhinac isle'eg yihiin, 'scalene' haddii kale.",
  "def triangle_type(a, b, c):\n    if a == b == c: return 'equilateral'\n    if a == b or b == c or a == c: return 'isosceles'\n    return 'scalene'",
  "2, 2, 2 => 'equilateral'", "!2, 2, 3 => 'isosceles'", "!3, 4, 5 => 'scalene'", "!3, 2, 2 => 'isosceles'")

T("COND",
  "Write a Python function that returns the shipping cost for an integer weight in kg: 5 if the weight is at most 1, 10 if it is more than 1 but at most 5, and otherwise 10 plus 2 for every kg above 5.",
  "Tulis function Python yang mengembalikan biaya pengiriman untuk berat bilangan bulat dalam kg: 5 jika berat maksimal 1, 10 jika lebih dari 1 tetapi maksimal 5, dan selain itu 10 ditambah 2 untuk setiap kg di atas 5.",
  "Qor function Python ah oo soo celisa kharashka rarka (shipping) ee culeys tiro dhan ah oo kg ah: 5 haddii culeysku yahay ugu badnaan 1, 10 haddii uu ka badan yahay 1 laakiin ugu badnaan 5, haddii kale 10 oo lagu daray 2 kg kasta oo ka sarreeya 5.",
  "def shipping_cost(w):\n    if w <= 1: return 5\n    if w <= 5: return 10\n    return 10 + 2 * (w - 5)",
  "1 => 5", "!2 => 10", "!5 => 10", "!8 => 16", "!6 => 12")

T("COND",
  "Write a Python function that transforms each number in a list: if the number is even, divide it by 2 (integer result); if it is odd, multiply it by 3 and add 1.",
  "Buat function Python yang mengubah setiap angka dalam list: jika angka genap, bagi dengan 2 (hasil bilangan bulat); jika ganjil, kalikan dengan 3 lalu tambah 1.",
  "Qor function Python ah oo beddesha number kasta oo liiska ku jira: haddii number-ku yahay even, u qaybi 2 (natiijo dhan); haddii uu yahay odd, ku dhufo 3 kadibna ku dar 1.",
  "def collatz_step(nums): return [x // 2 if x % 2 == 0 else 3 * x + 1 for x in nums]",
  "[4,6] => [2,3]", "![3,5] => [10,16]", "![1,2,7] => [4,1,22]", "[] => []")

T("COND",
  "Write a Python function that returns a sorted copy of a list: in descending order if the flag descending is True, and in ascending order otherwise.",
  "Tulis function Python yang mengembalikan salinan list yang sudah diurutkan: secara descending jika flag descending bernilai True, dan secara ascending jika tidak.",
  "Qor function Python ah oo soo celisa nuqul liis oo la kala sooray: descending haddii flag-ga descending yahay True, ascending haddii kale.",
  "def sort_by_flag(nums, descending): return sorted(nums, reverse=bool(descending))",
  "[2,3,1], False => [1,2,3]", "![2,3,1], True => [3,2,1]", "!~[2,3,1], True => [3,2,1]")

T("COND",
  "Write a Python function login_check(user, pwd, attempts) that returns 'locked' if attempts is 3 or more; otherwise 'ok' if user is 'admin' and pwd is '1234'; and 'denied' in every other case.",
  "Buat function Python login_check(user, pwd, attempts) yang mengembalikan 'locked' jika attempts 3 atau lebih; jika tidak, 'ok' bila user adalah 'admin' dan pwd adalah '1234'; dan 'denied' untuk kasus lainnya.",
  "Qor function Python login_check(user, pwd, attempts) oo soo celisa 'locked' haddii attempts yahay 3 ama ka badan; haddii kale 'ok' haddii user-ku yahay 'admin' pwd-gana yahay '1234'; 'denied' xaalad kasta oo kale.",
  "def login_check(user, pwd, attempts):\n    if attempts >= 3: return 'locked'\n    if user == 'admin' and pwd == '1234': return 'ok'\n    return 'denied'",
  "'admin','1234',0 => 'ok'", "!'admin','1234',3 => 'locked'", "!'admin','0000',1 => 'denied'", "!'bob','1234',2 => 'denied'")

T("COND",
  "Write a Python function that computes the final price: if the customer is a member and the price is above 100, apply a 20% discount; if the customer is a member and the price is 100 or less, apply a 10% discount; otherwise no discount.",
  "Tulis function Python yang menghitung harga akhir: jika pelanggan adalah member dan harga di atas 100, beri diskon 20%; jika member dan harga 100 atau kurang, beri diskon 10%; selain itu tidak ada diskon.",
  "Qor function Python ah oo xisaabisa qiimaha ugu dambeeya: haddii macmiilku yahay member oo qiimuhu ka sarreeyo 100, ka dhig 20% dhimis (discount); haddii uu yahay member oo qiimuhu yahay 100 ama ka yar, 10% discount; haddii kale discount ma jiro.",
  "def final_price(price, is_member):\n    if is_member and price > 100: return price * 0.8\n    if is_member: return price * 0.9\n    return price",
  "200, True => 160.0", "!100, True => 90.0", "!50, False => 50", "!200, False => 200")

T("COND",
  "Write a Python function that returns the first positive number in a list; if the list has no positive number, return -1.",
  "Buat function Python yang mengembalikan angka positif pertama dalam list; jika tidak ada angka positif, kembalikan -1.",
  "Qor function Python ah oo soo celisa number-ka positive ee ugu horreeya liiska; haddii aysan jirin number positive ah, soo celi -1.",
  "def first_positive(nums):\n    for x in nums:\n        if x > 0: return x\n    return -1",
  "[-1,0,4,5] => 4", "![-2,-3] => -1", "![0] => -1", "![] => -1")

T("COND",
  "Write a Python function that returns 'vowel' if a single character is a vowel (a, e, i, o, u in either case), 'consonant' if it is any other letter, and 'other' if it is not a letter.",
  "Tulis function Python yang mengembalikan 'vowel' jika sebuah karakter adalah huruf vokal (a, e, i, o, u, huruf besar atau kecil), 'consonant' jika huruf lainnya, dan 'other' jika bukan huruf.",
  "Qor function Python ah oo soo celisa 'vowel' haddii xarfuhu yahay shaqal (a, e, i, o, u, weyn ama yar), 'consonant' haddii uu yahay xarf kale, 'other' haddii uusan ahayn xarf.",
  "def char_kind(ch):\n    if ch.isalpha() and ch.lower() in 'aeiou': return 'vowel'\n    if ch.isalpha(): return 'consonant'\n    return 'other'",
  "'a' => 'vowel'", "!'E' => 'vowel'", "!'z' => 'consonant'", "!'7' => 'other'")

T("COND",
  "Write a Python function that counts the words in a list whose length is at least minlen; if minlen is None, count all the words.",
  "Buat function Python yang menghitung kata dalam list yang panjangnya minimal minlen; jika minlen adalah None, hitung semua kata.",
  "Qor function Python ah oo tiriya erayada liiska ee dhererkoodu yahay ugu yaraan minlen; haddii minlen yahay None, tiri dhammaan erayada.",
  "def count_long_words(words, minlen):\n    if minlen is None: return len(words)\n    return sum(1 for w in words if len(w) >= minlen)",
  "['a','bb','ccc'], 2 => 2", "!['a','bb'], None => 2", "!['abc','de'], 3 => 1")

T("COND",
  "Write a Python function that returns the tuple (a, b) if a is less than or equal to b, and the tuple (b, a) otherwise.",
  "Tulis function Python yang mengembalikan tuple (a, b) jika a kurang dari atau sama dengan b, dan tuple (b, a) jika tidak.",
  "Qor function Python ah oo soo celisa tuple (a, b) haddii a ka yar yahay ama le'eg yahay b, tuple (b, a) haddii kale.",
  "def ordered_pair(a, b): return (a, b) if a <= b else (b, a)",
  "1, 2 => (1, 2)", "!2, 1 => (1, 2)", "!3, 3 => (3, 3)")

T("COND",
  "Write a Python function that parses a string: if it is a valid integer, return it as an int; otherwise, if it is a valid decimal number, return it as a float; otherwise return None.",
  "Buat function Python yang mem-parse sebuah string: jika berupa bilangan bulat yang valid, kembalikan sebagai int; jika tidak, dan berupa bilangan desimal yang valid, kembalikan sebagai float; selain itu kembalikan None.",
  "Qor function Python ah oo falanqeysa string: haddii uu yahay tiro dhan oo sax ah, soo celi int; haddii kale, haddii uu yahay tiro jajab ah oo sax ah, soo celi float; haddii kale soo celi None.",
  "def parse_number(s):\n    try: return int(s)\n    except ValueError: pass\n    try: return float(s)\n    except ValueError: return None",
  "'12' => 12", "!'3.5' => 3.5", "!'abc' => None", "!'-7' => -7")

T("COND",
  "Write a Python function that returns a BMI category from weight in kg and height in meters, where BMI = weight / height squared: 'underweight' if BMI is below 18.5, 'normal' if below 25, 'overweight' if below 30, and 'obese' otherwise.",
  "Tulis function Python yang mengembalikan kategori BMI dari berat badan (kg) dan tinggi (meter), dengan BMI = berat / tinggi kuadrat: 'underweight' jika BMI di bawah 18.5, 'normal' jika di bawah 25, 'overweight' jika di bawah 30, dan 'obese' jika selain itu.",
  "Qor function Python ah oo soo celisa qaybta BMI iyadoo laga eegayo culeyska (kg) iyo dhererka (mitir), halkaas oo BMI = culeys / dherer isku-dhuftay: 'underweight' haddii BMI ka hooseeyo 18.5, 'normal' haddii ka hooseeyo 25, 'overweight' haddii ka hooseeyo 30, 'obese' haddii kale.",
  "def bmi_category(weight, height):\n    bmi = weight / (height * height)\n    if bmi < 18.5: return 'underweight'\n    if bmi < 25: return 'normal'\n    if bmi < 30: return 'overweight'\n    return 'obese'",
  "50, 1.8 => 'underweight'", "!70, 1.75 => 'normal'", "!85, 1.75 => 'overweight'", "!100, 1.75 => 'obese'")

T("COND",
  "Write a Python function apply_op(a, b, op) that returns a+b, a-b or a*b when op is '+', '-' or '*'; for '/', return a/b but return None if b is zero; for any other operator, raise a ValueError.",
  "Tulis function Python apply_op(a, b, op) yang mengembalikan a+b, a-b atau a*b ketika op adalah '+', '-' atau '*'; untuk '/', kembalikan a/b tetapi kembalikan None jika b nol; untuk operator lain, raise ValueError.",
  "Qor function Python apply_op(a, b, op) oo soo celisa a+b, a-b ama a*b marka op yahay '+', '-' ama '*'; '/' waxay soo celisaa a/b laakiin None haddii b eber yahay; haddii operator kale yahay, raise ValueError.",
  "def apply_op(a, b, op):\n    if op == '+': return a + b\n    if op == '-': return a - b\n    if op == '*': return a * b\n    if op == '/': return None if b == 0 else a / b\n    raise ValueError(op)",
  "2, 3, '+' => 5", "6, 3, '/' => 2.0", "!1, 0, '/' => None", "!1, 2, '%' => ValueError")

# ----------------------------------------------------------------------------------------
# NUMERIC (25)
# ----------------------------------------------------------------------------------------
T("NUM",
  "Write a Python function that returns the k largest numbers of a list in descending order.",
  "Buat function Python yang mengembalikan k angka terbesar dari list, diurutkan secara descending.",
  "Qor function Python ah oo soo celisa k numbers ee ugu waaweyn liiska, oo u kala horreeya descending.",
  "def top_k(nums, k): return sorted(nums, reverse=True)[:k]",
  "[1,5,3,4], 2 => [5,4]", "![1,5,3], 1 => [5]", "![1,2], 5 => [2,1]", "![1,2,3], 0 => []")

T("NUM",
  "Write a Python function that returns a list of the squares of the first n positive integers.",
  "Tulis function Python yang mengembalikan list kuadrat dari n bilangan bulat positif pertama.",
  "Qor function Python ah oo soo celisa list isku-dhufashada (squares) n tirooyinka dhan ee positive ah ee ugu horreeya.",
  "def first_squares(n): return [i * i for i in range(1, n + 1)]",
  "3 => [1,4,9]", "!1 => [1]", "!0 => []")

T("NUM",
  "Write a Python function that returns every third element of a list, starting with the third element (the elements at positions 3, 6, 9, ... counting from 1).",
  "Buat function Python yang mengembalikan setiap elemen ketiga dari list, dimulai dari elemen ketiga (elemen pada posisi 3, 6, 9, ... dihitung dari 1).",
  "Qor function Python ah oo soo celisa walax kasta oo saddexaad liiska, laga bilaabo walaxda saddexaad (walaxaha booska 3, 6, 9, ... laga tirinayo 1).",
  "def every_third(lst): return lst[2::3]",
  "[1,2,3,4,5,6] => [3,6]", "!['a','b'] => []", "![1,2,3,4,5,6,7,8,9,10] => [3,6,9]")

T("NUM",
  "Write a Python function that repeats a string exactly n times, separated by a hyphen.",
  "Tulis function Python yang mengulang sebuah string tepat n kali, dipisahkan dengan tanda hubung (-).",
  "Qor function Python ah oo ku celceliya string saxdii n jeer, iyadoo lagu kala soocayo xarriiq (-).",
  "def repeat_join(s, n): return '-'.join([s] * n)",
  "'ab', 3 => 'ab-ab-ab'", "!'x', 1 => 'x'", "!'x', 0 => ''")

T("NUM",
  "Write a Python function that returns a list of exactly n elements: pad the given list with zeros at the end if it is shorter than n, or cut it to its first n elements if it is longer.",
  "Buat function Python yang mengembalikan list dengan tepat n elemen: tambahkan 0 di akhir jika list lebih pendek dari n, atau potong menjadi n elemen pertama jika lebih panjang.",
  "Qor function Python ah oo soo celisa list leh saxdii n walax: ku dar eber (0) dhamaadka haddii liisku ka gaaban yahay n, ama ka gooy n walax ee ugu horreeya haddii uu ka dheer yahay.",
  "def fit_length(lst, n): return (list(lst) + [0] * n)[:n]",
  "[1,2], 4 => [1,2,0,0]", "![1,2,3,4,5], 3 => [1,2,3]", "![1], 1 => [1]", "![], 2 => [0,0]")

T("NUM",
  "Write a Python function that counts how many numbers in a list are strictly greater than 10.",
  "Tulis function Python yang menghitung berapa banyak angka dalam list yang benar-benar lebih besar dari 10.",
  "Qor function Python ah oo tiriya immisa number oo liiska ku jira ayaa si adag uga weyn 10.",
  "def count_gt_10(nums): return sum(1 for x in nums if x > 10)",
  "[5,15,20] => 2", "![10,11] => 1", "![10,10] => 0")

T("NUM",
  "Write a Python function that returns the words of a sentence that have more than n letters.",
  "Buat function Python yang mengembalikan kata-kata dalam kalimat yang memiliki lebih dari n huruf.",
  "Qor function Python ah oo soo celisa erayada jumlada ee leh in ka badan n xarfo.",
  "def words_longer_than(s, n): return [w for w in s.split() if len(w) > n]",
  "'a bb ccc', 1 => ['bb','ccc']", "!'abc abcd', 3 => ['abcd']", "!'hi', 5 => []")

T("NUM",
  "Write a Python function that returns the words from a list that contain at least 2 vowels (a, e, i, o, u, lowercase).",
  "Tulis function Python yang mengembalikan kata dari list yang mengandung minimal 2 huruf vokal (a, e, i, o, u, huruf kecil).",
  "Qor function Python ah oo soo celisa erayada liiska ee ka kooban ugu yaraan 2 shaqal (a, e, i, o, u, xarfo yaryar).",
  "def words_with_2_vowels(words): return [w for w in words if sum(c in 'aeiou' for c in w) >= 2]",
  "['tree','sky','book'] => ['tree','book']", "!['cat','idea'] => ['idea']", "!['aa'] => ['aa']")

T("NUM",
  "Write a Python function that returns, as a sorted list, the characters that appear exactly twice in a string.",
  "Buat function Python yang mengembalikan, dalam bentuk list terurut, karakter yang muncul tepat dua kali dalam string.",
  "Qor function Python ah oo soo celisa, liis la kala sooray ahaan, xarfaha ka muuqda saxdii laba jeer string-ka.",
  "def appear_twice(s): return sorted(c for c in set(s) if s.count(c) == 2)",
  "'aabbb' => ['a']", "!'abcabc' => ['a','b','c']", "!'aaa' => []", "!'' => []")

T("NUM",
  "Write a Python function that returns the sum of the first n elements of a list.",
  "Tulis function Python yang mengembalikan jumlah n elemen pertama dari list.",
  "Qor function Python ah oo soo celisa wadarta n walax ee ugu horreeya liiska.",
  "def sum_first_n(lst, n): return sum(lst[:n])",
  "[1,2,3,4], 2 => 3", "![1,2], 5 => 3", "![5,6], 0 => 0")

T("NUM",
  "Write a Python function that returns the second largest distinct number in a list, or None if the list has fewer than two distinct numbers.",
  "Buat function Python yang mengembalikan angka terbesar kedua yang berbeda dalam list, atau None jika list memiliki kurang dari dua angka berbeda.",
  "Qor function Python ah oo soo celisa number-ka labaad ee ugu weyn (kala duwan) liiska, ama None haddii liisku leeyahay ka yar laba number oo kala duwan.",
  "def second_largest(nums):\n    d = sorted(set(nums), reverse=True)\n    return d[1] if len(d) >= 2 else None",
  "[1,3,2] => 2", "![5,5,3] => 3", "![4,4] => None", "![] => None")

T("NUM",
  "Write a Python function that splits a list into consecutive chunks of exactly the given size, dropping the last chunk if it is smaller than that size.",
  "Tulis function Python yang membagi list menjadi potongan berurutan dengan ukuran tepat sesuai size, dan buang potongan terakhir jika ukurannya lebih kecil dari size.",
  "Qor function Python ah oo u kala qaybisa liis qaybo isku xigta oo leh cabbirka saxda ah ee la siiyay, adigoo tuuraya qaybta u dambaysa haddii ay ka yar tahay cabbirkaas.",
  "def full_chunks(lst, size): return [lst[i:i + size] for i in range(0, len(lst) - size + 1, size)]",
  "[1,2,3,4], 2 => [[1,2],[3,4]]", "![1,2,3,4,5], 2 => [[1,2],[3,4]]", "![1,2], 3 => []")

T("NUM",
  "Write a Python function that returns the numbers from a list that lie between lo and hi, including both lo and hi.",
  "Buat function Python yang mengembalikan angka dari list yang berada di antara lo dan hi, termasuk lo dan hi.",
  "Qor function Python ah oo soo celisa numbers-ka liiska ee u dhexeeya lo iyo hi, oo ay ku jiraan lo iyo hi labadaba.",
  "def in_range(nums, lo, hi): return [x for x in nums if lo <= x <= hi]",
  "[1,5,10], 2, 8 => [5]", "![1,5,10], 1, 10 => [1,5,10]", "![0,11], 1, 10 => []")

T("NUM",
  "Write a Python function that returns the n-th Fibonacci number where F(0) = 0 and F(1) = 1.",
  "Tulis function Python yang mengembalikan bilangan Fibonacci ke-n dengan F(0) = 0 dan F(1) = 1.",
  "Qor function Python ah oo soo celisa tirada Fibonacci ee n-aad halkaas oo F(0) = 0 iyo F(1) = 1.",
  "def fib(n):\n    a, b = 0, 1\n    for _ in range(n): a, b = b, a + b\n    return a",
  "0 => 0", "!1 => 1", "!10 => 55", "!2 => 1")

T("NUM",
  "Write a Python function that returns the positive multiples of k that are strictly below n, as a list.",
  "Buat function Python yang mengembalikan kelipatan positif dari k yang benar-benar di bawah n, dalam bentuk list.",
  "Qor function Python ah oo soo celisa lakabka togan (positive multiples) ee k oo si adag uga hooseeya n, liis ahaan.",
  "def multiples_below(n, k): return list(range(k, n, k))",
  "10, 3 => [3,6,9]", "!9, 3 => [3,6]", "!3, 5 => []")

T("NUM",
  "Write a Python function that returns the last n characters of a string; if the string is shorter than n, return the whole string.",
  "Tulis function Python yang mengembalikan n karakter terakhir dari string; jika string lebih pendek dari n, kembalikan seluruh string.",
  "Qor function Python ah oo soo celisa n xarfo ee ugu dambeeya string-ka; haddii string-ku ka gaaban yahay n, soo celi string-ka oo dhan.",
  "def last_n(s, n): return s[-n:] if n > 0 else ''",
  "'hello', 2 => 'lo'", "!'hi', 5 => 'hi'", "!'hi', 0 => ''", "!'hi', 2 => 'hi'")

T("NUM",
  "Write a Python function that counts the pairs of positions i < j in a list whose values sum to target.",
  "Buat function Python yang menghitung jumlah pasangan posisi i < j dalam list yang nilainya berjumlah target.",
  "Qor function Python ah oo tiriya lammaanaha meelaha i < j ee liiska oo qiimayaashooda wadartoodu tahay target.",
  "def count_pairs(nums, target): return sum(1 for i in range(len(nums)) for j in range(i + 1, len(nums)) if nums[i] + nums[j] == target)",
  "[1,2,3,4], 5 => 2", "![2,2,2], 4 => 3", "![1], 2 => 0")

T("NUM",
  "Write a Python function that returns True if a list contains exactly 3 even numbers, and False otherwise.",
  "Tulis function Python yang mengembalikan True jika list berisi tepat 3 angka genap, dan False jika tidak.",
  "Qor function Python ah oo soo celisa True haddii liisku ka kooban yahay saxdii 3 number oo even ah, False haddii kale.",
  "def exactly_three_even(nums): return sum(1 for x in nums if x % 2 == 0) == 3",
  "[2,4,6] => True", "![2,4] => False", "![2,4,6,8] => False", "![1,2,4,6,7] => True")

T("NUM",
  "Write a Python function that rounds a number to 2 decimal places.",
  "Buat function Python yang membulatkan angka sampai 2 angka desimal.",
  "Qor function Python ah oo 'round' ku sameysa number-ka ilaa 2 decimal places.",
  "def round2(x): return round(x, 2)",
  "3.14159 => 3.14", "!2.567 => 2.57", "!10 => 10")

T("NUM",
  "Write a Python function that returns True if the sum of the digits of a non-negative integer is at most 10, and False otherwise.",
  "Tulis function Python yang mengembalikan True jika jumlah digit dari bilangan bulat non-negatif maksimal 10, dan False jika tidak.",
  "Qor function Python ah oo soo celisa True haddii wadarta digits-ka tiro dhan oo aan negative ahayn ay tahay ugu badnaan 10, False haddii kale.",
  "def digit_sum_small(n): return sum(int(c) for c in str(n)) <= 10",
  "123 => True", "!19 => True", "!29 => False", "!6667 => False")

T("NUM",
  "Write a Python function that returns True if a password is valid: it must have at least 8 characters, at most 20 characters, and at least one digit.",
  "Buat function Python yang mengembalikan True jika password valid: harus memiliki minimal 8 karakter, maksimal 20 karakter, dan minimal satu digit.",
  "Qor function Python ah oo soo celisa True haddii password-ku sax yahay: waa inuu lahaadaa ugu yaraan 8 xarfo, ugu badnaan 20 xarfo, iyo ugu yaraan hal digit.",
  "def valid_password(pw): return 8 <= len(pw) <= 20 and any(c.isdigit() for c in pw)",
  "'abcdefg1' => True", "!'abcdef1' => False", "!'abcdefgh' => False", "!'a1'*10 => True", "!'a1'*11 => False")

T("NUM",
  "Write a Python function that returns a list in which each element of the input appears exactly 3 times in a row.",
  "Tulis function Python yang mengembalikan list di mana setiap elemen input muncul tepat 3 kali berturut-turut.",
  "Qor function Python ah oo soo celisa liis uu walax kasta oo input-ka ah ka muuqdo saxdii 3 jeer oo isku xigta.",
  "def triple_each(lst): return [x for x in lst for _ in range(3)]",
  "[1,2] => [1,1,1,2,2,2]", "!['a'] => ['a','a','a']", "![] => []")

T("NUM",
  "Write a Python function that caps every number in a list at 100: values above 100 become 100, and other values stay the same.",
  "Buat function Python yang membatasi setiap angka dalam list maksimal 100: nilai di atas 100 menjadi 100, nilai lainnya tetap.",
  "Qor function Python ah oo xadiddisa number kasta oo liiska ku jira ugu badnaan 100: qiimayaasha ka sarreeya 100 waxay noqonayaan 100, kuwa kale isma beddelayaan.",
  "def cap_100(nums): return [min(x, 100) for x in nums]",
  "[50,150] => [50,100]", "![100,101] => [100,100]", "![-5] => [-5]")

T("NUM",
  "Write a Python function that returns the age group of an integer age: 'child' if the age is below 13, 'teen' if it is from 13 to 19 inclusive, and 'adult' if it is 20 or more.",
  "Tulis function Python yang mengembalikan kelompok usia dari umur bilangan bulat: 'child' jika umur di bawah 13, 'teen' jika dari 13 sampai 19 (inklusif), dan 'adult' jika 20 atau lebih.",
  "Qor function Python ah oo soo celisa kooxda da'da ee da' tiro dhan ah: 'child' haddii da'du ka hooseyso 13, 'teen' haddii ay ka tahay 13 ilaa 19 (oo ay ku jiraan), 'adult' haddii ay tahay 20 ama ka badan.",
  "def age_group(age):\n    if age < 13: return 'child'\n    if age <= 19: return 'teen'\n    return 'adult'",
  "5 => 'child'", "!13 => 'teen'", "!19 => 'teen'", "!20 => 'adult'", "!12 => 'child'")

T("NUM",
  "Write a Python function that counts the words in a sentence that have at most n characters.",
  "Buat function Python yang menghitung kata dalam kalimat yang memiliki maksimal n karakter.",
  "Qor function Python ah oo tiriya erayada jumlada ee leh ugu badnaan n xarfo.",
  "def count_short_words(s, n): return sum(1 for w in s.split() if len(w) <= n)",
  "'a bb ccc', 2 => 2", "!'abc abcd', 3 => 1", "!'hello', 4 => 0", "!'', 3 => 0")

# ----------------------------------------------------------------------------------------
# PLAIN / CONTROL (25)
# ----------------------------------------------------------------------------------------
T("PLAIN",
  "Write a Python function that reverses a string.",
  "Tulis function Python untuk membalik sebuah string.",
  "Qor function Python ah oo rogta string.",
  "def reverse_string(s): return s[::-1]",
  "'abc' => 'cba'", "'' => ''", "'ab cd' => 'dc ba'")

T("PLAIN",
  "Write a Python function that capitalizes the first letter of every word in a sentence.",
  "Buat function Python yang mengubah huruf pertama setiap kata dalam kalimat menjadi huruf kapital.",
  "Qor function Python ah oo xarafka ugu horreeya erey kasta ka dhigta weyn (capital).",
  "def capitalize_words(s): return ' '.join(w.capitalize() for w in s.split(' '))",
  "'hello world' => 'Hello World'", "'a' => 'A'", "'tom and jerry' => 'Tom And Jerry'")

T("PLAIN",
  "Write a Python function that returns the sum of the numbers in a list.",
  "Tulis function Python yang mengembalikan jumlah semua angka dalam list.",
  "Qor function Python ah oo soo celisa wadarta numbers-ka liiska.",
  "def sum_list(nums): return sum(nums)",
  "[1,2,3] => 6", "[] => 0", "[-1,1] => 0")

T("PLAIN",
  "Write a Python function that checks whether a string is a palindrome.",
  "Buat function Python yang memeriksa apakah sebuah string adalah palindrom.",
  "Qor function Python ah oo hubisa in string-ku yahay palindrome.",
  "def is_palindrome(s): return s == s[::-1]",
  "'aba' => True", "'ab' => False", "'' => True")

T("PLAIN",
  "Write a Python function that counts the vowels (a, e, i, o, u) in a lowercase string.",
  "Tulis function Python yang menghitung huruf vokal (a, e, i, o, u) dalam string huruf kecil.",
  "Qor function Python ah oo tiriya shaqallada (a, e, i, o, u) string xarfo yaryar ah.",
  "def count_vowels(s): return sum(c in 'aeiou' for c in s)",
  "'hello' => 2", "'xyz' => 0", "'aeiou' => 5")

T("PLAIN",
  "Write a Python function that returns the factorial of n.",
  "Buat function Python yang mengembalikan faktorial dari n.",
  "Qor function Python ah oo soo celisa factorial-ka n.",
  "def factorial(n):\n    r = 1\n    for i in range(2, n + 1): r *= i\n    return r",
  "5 => 120", "0 => 1", "1 => 1")

T("PLAIN",
  "Write a Python function that flattens a nested list of arbitrary depth into a single list.",
  "Tulis function Python yang meratakan list bersarang dengan kedalaman bebas menjadi satu list.",
  "Qor function Python ah oo ka dhigta liis ku-ku-jira (nested) oo qoto dheer ah liis keliya.",
  "def deep_flatten(lst):\n    out = []\n    for x in lst:\n        if isinstance(x, list): out.extend(deep_flatten(x))\n        else: out.append(x)\n    return out",
  "[1,[2,[3]]] => [1,2,3]", "[] => []", "[[[]]] => []")

T("PLAIN",
  "Write a Python function that returns the unique values of a list in sorted order.",
  "Buat function Python yang mengembalikan nilai unik dari list dalam urutan terurut.",
  "Qor function Python ah oo soo celisa qiimayaasha gaarka ah (unique) ee liiska oo la kala sooray.",
  "def unique_sorted(lst): return sorted(set(lst))",
  "[3,1,3,2] => [1,2,3]", "[] => []", "['b','a','b'] => ['a','b']")

T("PLAIN",
  "Write a Python function that counts how many times each word appears in a sentence and returns a dictionary.",
  "Tulis function Python yang menghitung berapa kali setiap kata muncul dalam kalimat dan mengembalikan dictionary.",
  "Qor function Python ah oo tiriya jeer imisa erey kasta ka muuqdo jumlada, kuna soo celisa dictionary.",
  "def word_count(s):\n    d = {}\n    for w in s.split(): d[w] = d.get(w, 0) + 1\n    return d",
  "'a b a' => {'a':2,'b':1}", "'' => {}", "'x' => {'x':1}")

T("PLAIN",
  "Write a Python function that transposes a matrix given as a list of lists.",
  "Buat function Python yang melakukan transpose pada matriks berbentuk list of list.",
  "Qor function Python ah oo rogta (transpose) matrix-ka oo liis liisas ah ah.",
  "def transpose(m): return [list(r) for r in zip(*m)]",
  "[[1,2],[3,4]] => [[1,3],[2,4]]", "[[1,2,3]] => [[1],[2],[3]]", "[[1],[2]] => [[1,2]]")

T("PLAIN",
  "Write a Python function that returns the greatest common divisor of two positive integers.",
  "Tulis function Python yang mengembalikan faktor persekutuan terbesar (FPB) dari dua bilangan bulat positif.",
  "Qor function Python ah oo soo celisa qaybiyaha guud ee ugu weyn (GCD) ee laba tiro dhan oo positive ah.",
  "def gcd(a, b):\n    while b: a, b = b, a % b\n    return a",
  "12, 18 => 6", "7, 5 => 1", "9, 3 => 3")

T("PLAIN",
  "Write a Python function that checks whether an integer is prime.",
  "Buat function Python yang memeriksa apakah sebuah bilangan bulat adalah bilangan prima.",
  "Qor function Python ah oo hubisa in tiro dhan tahay prime.",
  "def is_prime(n):\n    if n < 2: return False\n    i = 2\n    while i * i <= n:\n        if n % i == 0: return False\n        i += 1\n    return True",
  "7 => True", "9 => False", "2 => True", "1 => False")

T("PLAIN",
  "Write a Python function that returns a dictionary with the frequency of each character in a string.",
  "Tulis function Python yang mengembalikan dictionary berisi frekuensi setiap karakter dalam string.",
  "Qor function Python ah oo soo celisa dictionary ka kooban inta jeer ee xarf kasta ka muuqdo string-ka.",
  "def char_freq(s):\n    d = {}\n    for c in s: d[c] = d.get(c, 0) + 1\n    return d",
  "'aab' => {'a':2,'b':1}", "'' => {}", "'xyx' => {'x':2,'y':1}")

T("PLAIN",
  "Write a Python function that merges two sorted lists into one sorted list.",
  "Buat function Python yang menggabungkan dua list terurut menjadi satu list terurut.",
  "Qor function Python ah oo isku daraysa laba liis oo la kala sooray ka dhigto hal liis oo la kala sooray.",
  "def merge_sorted(a, b): return sorted(list(a) + list(b))",
  "[1,3],[2,4] => [1,2,3,4]", "[],[1] => [1]", "[1,1],[1] => [1,1,1]")

T("PLAIN",
  "Write a Python function that joins a list of strings into one string separated by commas.",
  "Tulis function Python yang menggabungkan list string menjadi satu string yang dipisahkan koma.",
  "Qor function Python ah oo isku xidhta liiska strings-ka hal string oo lagu kala soocay comma.",
  "def join_commas(strs): return ','.join(strs)",
  "['a','b'] => 'a,b'", "[] => ''", "['x'] => 'x'")

T("PLAIN",
  "Write a Python function that returns the largest number in a list.",
  "Buat function Python yang mengembalikan angka terbesar dalam list.",
  "Qor function Python ah oo soo celisa number-ka ugu weyn liiska.",
  "def largest(nums): return max(nums)",
  "[1,3,2] => 3", "[-5,-2] => -2", "[7] => 7")

T("PLAIN",
  "Write a Python function that converts a temperature from Celsius to Fahrenheit.",
  "Tulis function Python yang mengonversi suhu dari Celsius ke Fahrenheit.",
  "Qor function Python ah oo ka beddesha heerkulka Celsius una beddesha Fahrenheit.",
  "def c_to_f(c): return c * 9 / 5 + 32",
  "0 => 32.0", "100 => 212.0", "-40 => -40.0")

T("PLAIN",
  "Write a Python function that checks whether two strings are anagrams of each other.",
  "Buat function Python yang memeriksa apakah dua string saling anagram.",
  "Qor function Python ah oo hubisa in laba string ay yihiin anagrams midba midka kale.",
  "def is_anagram(a, b): return sorted(a) == sorted(b)",
  "'listen','silent' => True", "'abc','abd' => False", "'a','aa' => False")

T("PLAIN",
  "Write a Python function that returns the binary representation of an integer as a string, such as '101' for 5.",
  "Tulis function Python yang mengembalikan representasi biner dari sebuah bilangan bulat sebagai string, misalnya '101' untuk 5.",
  "Qor function Python ah oo soo celisa matalaadda binary ee tiro dhan oo string ah, tusaale ahaan '101' ee 5.",
  "def to_binary(n): return bin(n)[2:]",
  "5 => '101'", "0 => '0'", "8 => '1000'")

T("PLAIN",
  "Write a Python function that swaps the case of every letter in a string.",
  "Buat function Python yang menukar huruf besar menjadi kecil dan sebaliknya pada setiap huruf dalam string.",
  "Qor function Python ah oo isbeddesha xarfaha weyn iyo yaryar string-ka.",
  "def swap_case(s): return s.swapcase()",
  "'aB' => 'Ab'", "'ABC' => 'abc'", "'a1' => 'A1'")

T("PLAIN",
  "Write a Python function that returns the sum of the digits of an integer.",
  "Tulis function Python yang mengembalikan jumlah digit dari sebuah bilangan bulat.",
  "Qor function Python ah oo soo celisa wadarta digits-ka tiro dhan.",
  "def digit_sum(n): return sum(int(c) for c in str(abs(n)))",
  "123 => 6", "0 => 0", "9 => 9")

T("PLAIN",
  "Write a Python function that builds a dictionary from a list of keys and a list of values of the same length.",
  "Buat function Python yang membuat dictionary dari list key dan list value dengan panjang yang sama.",
  "Qor function Python ah oo ka dhisa dictionary liis keys iyo liis values oo isku dherer ah.",
  "def make_dict(keys, values): return dict(zip(keys, values))",
  "['a','b'],[1,2] => {'a':1,'b':2}", "[],[] => {}", "['k'],[None] => {'k':None}")

T("PLAIN",
  "Write a Python function that rotates a list to the left by one position, moving the first element to the end.",
  "Tulis function Python yang memutar list ke kiri satu posisi, memindahkan elemen pertama ke akhir.",
  "Qor function Python ah oo u rogta liis dhanka bidix hal boos, adigoo u rarayo walaxda koowaad dhamaadka.",
  "def rotate_left(lst): return list(lst[1:]) + list(lst[:1])",
  "[1,2,3] => [2,3,1]", "[1] => [1]", "[] => []")

T("PLAIN",
  "Write a Python function that returns a list with the length of each word in a sentence.",
  "Buat function Python yang mengembalikan list berisi panjang setiap kata dalam kalimat.",
  "Qor function Python ah oo soo celisa liis ka kooban dhererka erey kasta jumlada.",
  "def word_lengths(s): return [len(w) for w in s.split()]",
  "'hi there' => [2,5]", "'' => []", "'a bb ccc' => [1,2,3]")

T("PLAIN",
  "Write a Python function that returns a list with the square of each number in a list.",
  "Tulis function Python yang mengembalikan list berisi kuadrat dari setiap angka dalam list.",
  "Qor function Python ah oo soo celisa liis ka kooban isku-dhufashada (square) number kasta liiska.",
  "def square_list(nums): return [x * x for x in nums]",
  "[1,2,3] => [1,4,9]", "[] => []", "[-2] => [4]")


# ----------------------------------------------------------------------------------------
@dataclass
class Task:
    id: str
    cat: str
    entry: str
    sig: str          # e.g. "def f(a, b)"
    en: str
    idn: str
    so: str
    solution: str
    tests: list = field(default_factory=list)   # list of dicts


_SIG_RE = re.compile(r"^(def\s+(\w+)\s*\([^)]*\))\s*:")


def _parse_test(spec: str) -> dict:
    critical = nomutate = False
    while spec and spec[0] in "!~":
        critical |= spec[0] == "!"
        nomutate |= spec[0] == "~"
        spec = spec[1:]
    args, expected = spec.split(" => ", 1)
    return {"args": args.strip(), "expected": expected.strip(),
            "critical": critical, "nomutate": nomutate}


def load_tasks() -> list[Task]:
    out = []
    for i, (cat, en, idn, so, sol, tests) in enumerate(_RAW, 1):
        m = _SIG_RE.match(sol.splitlines()[0])
        assert m, f"cannot parse signature of task {i}: {sol[:40]}"
        out.append(Task(id=f"T{i:03d}", cat=cat, entry=m.group(2), sig=m.group(1),
                        en=en, idn=idn, so=so, solution=sol,
                        tests=[_parse_test(t) for t in tests]))
    return out


TASKS = load_tasks()

if __name__ == "__main__":
    from collections import Counter
    print(len(TASKS), Counter(t.cat for t in TASKS))
