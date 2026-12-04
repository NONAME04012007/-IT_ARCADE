"""Java Debugger challenges (data only). Every challenge is a complete `Main` class.

`code` is buggy, `solution` is a verified fix, `expected` is the exact stdout of a correct program.
`need`/`ban` are regexes used only for the fallback validator when real Java cannot be run.
"""


def C(id, title, task, code, solution, expected, hints, explain, need=(), ban=()):
    return dict(id=id, title=title, task=task, code=code.strip("\n") + "\n", solution=solution.strip("\n") + "\n",
                expected=expected, hints=list(hints), explain=explain, need=list(need), ban=list(ban))


LEVEL_1 = [
    C("l1_semicolon", "Missing semicolon", "The program should print Hello, Java!",
      '''public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, Java!")
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        System.out.println("Hello, Java!");
    }
}''', "Hello, Java!\n",
      ["Read the compiler message: it names the line.", "Every Java statement ends with a certain character.", "Add ; after the println call."],
      "Java statements end with a semicolon. The compiler reports the line where it noticed the problem.",
      need=[r'println\("Hello, Java!"\)\s*;']),
    C("l1_string", "Unclosed string", "Print: Debugging is fun",
      '''public class Main {
    public static void main(String[] args) {
        System.out.println("Debugging is fun);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        System.out.println("Debugging is fun");
    }
}''', "Debugging is fun\n",
      ["Look at the quotation marks.", "A String literal needs an opening and a closing quote.", "Add the closing \" before the )."],
      "String literals are wrapped in double quotes; a missing closing quote is a compile error.",
      need=[r'"Debugging is fun"\s*\)\s*;']),
    C("l1_case", "Wrong capitalisation", "Print: Welcome",
      '''public class Main {
    public static void main(String[] args) {
        system.out.println("Welcome");
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        System.out.println("Welcome");
    }
}''', "Welcome\n",
      ["Java is case-sensitive.", "The class is called System, with a capital S.", "Change system to System."],
      "Java is case-sensitive: System and system are different names.",
      need=[r'\bSystem\.out\.println'], ban=[r'\bsystem\.out']),
    C("l1_brace", "Missing brace", "Print: Loop done",
      '''public class Main {
    public static void main(String[] args) {
        for (int i = 0; i < 2; i++) {
            int x = i;
        System.out.println("Loop done");
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        for (int i = 0; i < 2; i++) {
            int x = i;
        }
        System.out.println("Loop done");
    }
}''', "Loop done\n",
      ["Count the opening and closing braces.", "The for loop body is never closed.", "Add } after int x = i;"],
      "Every { needs a matching }. Indenting your code makes missing braces easier to spot.",
      need=[r'int x = i;\s*\}']),
    C("l1_type", "Wrong keyword", "Print the text stored in the variable.",
      '''public class Main {
    public static void main(String[] args) {
        string message = "Ready";
        System.out.println(message);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        String message = "Ready";
        System.out.println(message);
    }
}''', "Ready\n",
      ["Look at the type name.", "Type names such as String start with a capital letter.", "Change string to String."],
      "String is a class, so its name is capitalised. Lowercase 'string' does not exist in Java.",
      need=[r'\bString message'], ban=[r'\bstring message']),
]

LEVEL_2 = [
    C("l2_offbyone", "Off by one", "Print the numbers 1 to 5, one per line.",
      '''public class Main {
    public static void main(String[] args) {
        for (int i = 1; i < 5; i++) {
            System.out.println(i);
        }
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        for (int i = 1; i <= 5; i++) {
            System.out.println(i);
        }
    }
}''', "1\n2\n3\n4\n5\n",
      ["Run it and see which number is missing.", "The condition i < 5 stops before 5.", "Use <= instead of <."],
      "Boundary conditions are a classic source of off-by-one errors.",
      need=[r'i\s*<=\s*5'], ban=[r'i\s*<\s*5\b']),
    C("l2_assign", "Assignment instead of comparison", "Print Even if the number is even, otherwise Odd.",
      '''public class Main {
    public static void main(String[] args) {
        int n = 7;
        if (n % 2 = 0) {
            System.out.println("Even");
        } else {
            System.out.println("Odd");
        }
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int n = 7;
        if (n % 2 == 0) {
            System.out.println("Even");
        } else {
            System.out.println("Odd");
        }
    }
}''', "Odd\n",
      ["One = assigns a value; comparing needs something else.", "Compare with two equals signs.", "Change n % 2 = 0 to n % 2 == 0."],
      "= assigns, == compares. Mixing them up is a very common bug.",
      need=[r'%\s*2\s*==\s*0']),
    C("l2_intdiv", "Integer division", "Print the average of 7 and 8, which is 7.5",
      '''public class Main {
    public static void main(String[] args) {
        int a = 7;
        int b = 8;
        double avg = (a + b) / 2;
        System.out.println(avg);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int a = 7;
        int b = 8;
        double avg = (a + b) / 2.0;
        System.out.println(avg);
    }
}''', "7.5\n",
      ["Run it: what is printed?", "Dividing an int by an int drops the fraction.", "Divide by 2.0 so the result is a double."],
      "Integer division truncates. Make one operand a double to keep the fraction.",
      need=[r'/\s*2\.0|\(double\)']),
    C("l2_sum", "Wrong accumulator", "Print the sum of 1 to 4, which is 10.",
      '''public class Main {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 1; i <= 4; i++) {
            sum = i;
        }
        System.out.println(sum);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int sum = 0;
        for (int i = 1; i <= 4; i++) {
            sum += i;
        }
        System.out.println(sum);
    }
}''', "10\n",
      ["The result is 4, not 10.", "The loop replaces sum each time instead of adding.", "Use sum += i;"],
      "An accumulator must add to its previous value, not overwrite it.",
      need=[r'sum\s*\+=\s*i|sum\s*=\s*sum\s*\+\s*i']),
    C("l2_condition", "Wrong condition", "Print Pass for scores of 50 or more, otherwise Fail. The score is 50.",
      '''public class Main {
    public static void main(String[] args) {
        int score = 50;
        if (score > 50) {
            System.out.println("Pass");
        } else {
            System.out.println("Fail");
        }
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int score = 50;
        if (score >= 50) {
            System.out.println("Pass");
        } else {
            System.out.println("Fail");
        }
    }
}''', "Pass\n",
      ["Test the boundary value 50.", "50 or more includes 50.", "Use >= instead of >."],
      "Choose > or >= carefully: boundary values decide the outcome.",
      need=[r'score\s*>=\s*50']),
]

LEVEL_3 = [
    C("l3_types", "Type mismatch", "Store 42 in a number variable and print it.",
      '''public class Main {
    public static void main(String[] args) {
        int answer = "42";
        System.out.println(answer);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int answer = 42;
        System.out.println(answer);
    }
}''', "42\n",
      ["An int cannot hold text.", "Remove the quotes.", "Write int answer = 42;"],
      "Each variable has a type. Quotes make a String, which cannot be assigned to an int.",
      need=[r'int answer\s*=\s*42\s*;']),
    C("l3_uninit", "Uninitialised variable", "Print the total of 3 and 4.",
      '''public class Main {
    public static void main(String[] args) {
        int total;
        int a = 3;
        int b = 4;
        System.out.println(total);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int total;
        int a = 3;
        int b = 4;
        total = a + b;
        System.out.println(total);
    }
}''', "7\n",
      ["Java will not read a local variable that has no value.", "Assign total before printing.", "Add total = a + b; before println."],
      "Local variables must be assigned before use.",
      need=[r'total\s*=\s*a\s*\+\s*b']),
    C("l3_scope", "Variable out of scope", "Print 9, the value computed inside the block.",
      '''public class Main {
    public static void main(String[] args) {
        if (true) {
            int value = 9;
        }
        System.out.println(value);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int value = 0;
        if (true) {
            value = 9;
        }
        System.out.println(value);
    }
}''', "9\n",
      ["Where is value declared?", "Variables only exist inside the braces they are declared in.", "Declare value before the if."],
      "A variable declared inside a block cannot be used after the block ends.",
      need=[r'int value\s*=\s*0\s*;\s*if']),
    C("l3_strcmp", "Comparing Strings", "Print Match if the two Strings have the same text.",
      '''public class Main {
    public static void main(String[] args) {
        String a = new String("java");
        String b = new String("java");
        if (a == b) {
            System.out.println("Match");
        } else {
            System.out.println("No match");
        }
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        String a = new String("java");
        String b = new String("java");
        if (a.equals(b)) {
            System.out.println("Match");
        } else {
            System.out.println("No match");
        }
    }
}''', "Match\n",
      ["== compares references for objects.", "Strings have a method to compare text.", "Use a.equals(b)."],
      "Use equals() to compare the contents of Strings; == compares whether they are the same object.",
      need=[r'a\.equals\(b\)'], ban=[r'a\s*==\s*b']),
    C("l3_concat", "Concatenation", "Print: Total: 12",
      '''public class Main {
    public static void main(String[] args) {
        int x = 5;
        int y = 7;
        System.out.println("Total: " + x + y);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int x = 5;
        int y = 7;
        System.out.println("Total: " + (x + y));
    }
}''', "Total: 12\n",
      ["Run it: you get Total: 57.", "The + joins text left to right.", "Put x + y in parentheses."],
      "After a String, + concatenates. Parentheses make Java add the numbers first.",
      need=[r'\(\s*x\s*\+\s*y\s*\)']),
]

LEVEL_4 = [
    C("l4_array", "Array out of bounds", "Print the last element of the array (30).",
      '''public class Main {
    public static void main(String[] args) {
        int[] data = {10, 20, 30};
        System.out.println(data[3]);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int[] data = {10, 20, 30};
        System.out.println(data[data.length - 1]);
    }
}''', "30\n",
      ["Array indexes start at 0.", "A 3-element array has indexes 0, 1 and 2.", "Use data[data.length - 1]."],
      "Valid indexes run from 0 to length - 1. Going beyond throws ArrayIndexOutOfBoundsException.",
      need=[r'data\[\s*(2|data\.length\s*-\s*1)\s*\]']),
    C("l4_return", "Missing return", "The method square should return the square of a number. Print 49.",
      '''public class Main {
    static int square(int n) {
        int result = n * n;
    }
    public static void main(String[] args) {
        System.out.println(square(7));
    }
}''',
      '''public class Main {
    static int square(int n) {
        int result = n * n;
        return result;
    }
    public static void main(String[] args) {
        System.out.println(square(7));
    }
}''', "49\n",
      ["The method promises an int.", "A method with a return type must return a value.", "Add return result;"],
      "A method that declares a return type must return a value on every path.",
      need=[r'return\s+(result|n\s*\*\s*n)\s*;']),
    C("l4_args", "Argument order", "Print 3 (10 minus 7) using the subtract method.",
      '''public class Main {
    static int subtract(int a, int b) {
        return a - b;
    }
    public static void main(String[] args) {
        System.out.println(subtract(7, 10));
    }
}''',
      '''public class Main {
    static int subtract(int a, int b) {
        return a - b;
    }
    public static void main(String[] args) {
        System.out.println(subtract(10, 7));
    }
}''', "3\n",
      ["The result is -3.", "Arguments are matched to parameters by position.", "Swap the arguments."],
      "Arguments are passed in order: the first argument becomes the first parameter.",
      need=[r'subtract\(\s*10\s*,\s*7\s*\)']),
    C("l4_loopsum", "Array loop", "Print the sum of the array, which is 60.",
      '''public class Main {
    public static void main(String[] args) {
        int[] nums = {10, 20, 30};
        int sum = 0;
        for (int i = 0; i <= nums.length; i++) {
            sum += nums[i];
        }
        System.out.println(sum);
    }
}''',
      '''public class Main {
    public static void main(String[] args) {
        int[] nums = {10, 20, 30};
        int sum = 0;
        for (int i = 0; i < nums.length; i++) {
            sum += nums[i];
        }
        System.out.println(sum);
    }
}''', "60\n",
      ["The program crashes on the last pass.", "i reaches nums.length, which is not a valid index.", "Use i < nums.length."],
      "Loops over arrays use < length, not <= length.",
      need=[r'i\s*<\s*nums\.length'], ban=[r'<=\s*nums\.length']),
    C("l4_static", "Static call", "Print 8 by calling the double method.",
      '''public class Main {
    int twice(int n) {
        return n * 2;
    }
    public static void main(String[] args) {
        System.out.println(twice(4));
    }
}''',
      '''public class Main {
    static int twice(int n) {
        return n * 2;
    }
    public static void main(String[] args) {
        System.out.println(twice(4));
    }
}''', "8\n",
      ["main is static.", "A static method cannot call an instance method directly.", "Make twice static."],
      "Static methods belong to the class, so they can only call other static methods without an object.",
      need=[r'static\s+int\s+twice']),
]

LEVEL_5 = [
    C("l5_grades", "Grade calculator", "Print the average of the scores as 82.5 and the grade B (90+ A, 80+ B, otherwise C).",
      '''public class Main {
    static String grade(double avg) {
        if (avg >= 90) {
            return "A";
        } else if (avg >= 80) {
            return "B";
        }
        return "C";
    }
    public static void main(String[] args) {
        int[] scores = {80, 85, 90, 75};
        int total = 0;
        for (int i = 0; i < scores.length; i++) {
            total += scores[i];
        }
        double avg = total / scores.length;
        System.out.println("Average: " + avg);
        System.out.println("Grade: " + grade(avg));
    }
}''',
      '''public class Main {
    static String grade(double avg) {
        if (avg >= 90) {
            return "A";
        } else if (avg >= 80) {
            return "B";
        }
        return "C";
    }
    public static void main(String[] args) {
        int[] scores = {80, 85, 90, 75};
        int total = 0;
        for (int i = 0; i < scores.length; i++) {
            total += scores[i];
        }
        double avg = (double) total / scores.length;
        System.out.println("Average: " + avg);
        System.out.println("Grade: " + grade(avg));
    }
}''', "Average: 82.5\nGrade: B\n",
      ["Run it: is the average 82.5?", "total / scores.length is integer division.", "Cast total to double first: (double) total / scores.length."],
      "Integer division hides decimals. Cast before dividing.",
      need=[r'\(double\)\s*total|total\s*/\s*\(double\)|total\s*\*\s*1\.0|1\.0\s*\*\s*total|total\s*/\s*scores\.length\s*\*\s*1\.0']),
    C("l5_final", "Final Boss: Word Counter", "Count how many words are longer than 3 letters. Expected: Long words: 3",
      '''public class Main {
    static boolean isLong(String w) {
        return w.length() > 3;
    }
    public static void main(String[] args) {
        String[] words = {"the", "quick", "brown", "fox", "jumps"};
        int count = 0;
        for (int i = 0; i <= words.length; i++) {
            if (isLong(words[i]) {
                count++;
            }
        }
        System.out.println("Long words: " + count)
    }
}''',
      '''public class Main {
    static boolean isLong(String w) {
        return w.length() > 3;
    }
    public static void main(String[] args) {
        String[] words = {"the", "quick", "brown", "fox", "jumps"};
        int count = 0;
        for (int i = 0; i < words.length; i++) {
            if (isLong(words[i])) {
                count++;
            }
        }
        System.out.println("Long words: " + count);
    }
}''', "Long words: 3\n",
      ["There are several bugs: compile errors first.", "Check the if parenthesis, the last semicolon and the loop limit.",
       "Fix: isLong(words[i])), add ; after println, and use i < words.length."],
      "Fix compile errors first, then runtime and logic errors. Work one error at a time.",
      need=[r'isLong\(words\[i\]\)\)', r'count\)\s*;', r'i\s*<\s*words\.length'], ban=[r'<=\s*words\.length']),
]

LEVELS = {1: LEVEL_1, 2: LEVEL_2, 3: LEVEL_3, 4: LEVEL_4, 5: LEVEL_5}


def challenges_for(level):
    return list(LEVELS[level])
