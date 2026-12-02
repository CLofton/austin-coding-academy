"""Python from zero: beginner lessons for AustIn Coding Academy.

Each lesson is a dict with slug, title, summary, and body (HTML).
Runnable code uses: <div class="runner" data-expect="..."><textarea>code</textarea></div>
data-expect is optional. When present, the learner's printed output is checked against it.
"""

LESSONS = [
{
"slug": "first-program",
"title": "Run your first Python program",
"summary": "Write one line of code and see it run. No setup needed.",
"body": """
<p>You are about to write your first program. It runs right here in your browser.</p>
<p>A program is a list of instructions. Python reads them from top to bottom and does each one.</p>

<h2>Say hello</h2>
<p>The <code>print()</code> instruction shows text on the screen. Put the text inside quotes.</p>
<p>Press <strong>Run</strong>.</p>
<div class="runner" data-expect="Hello, world!"><textarea>print("Hello, world!")</textarea></div>
<p>The first run takes a few seconds while Python loads. After that it is fast.</p>

<h2>Your turn</h2>
<p>Change the text so it prints your own name. Then press Run again.</p>
<div class="runner"><textarea>print("My name is ...")</textarea></div>

<h2>More than one line</h2>
<p>Each <code>print()</code> makes a new line. Lines that start with <code>#</code> are notes for people. Python skips them.</p>
<div class="runner"><textarea># This is a comment. Python ignores it.
print("Line one")
print("Line two")
print("Line three")</textarea></div>

<h2>Numbers work too</h2>
<p>Leave out the quotes and Python does the math for you.</p>
<div class="runner" data-expect="12"><textarea>print(7 + 5)</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>Make the box below print exactly <code>I can code.</code> Then press Run.</p>
<div class="runner" data-expect="I can code."><textarea>print("")</textarea></div>
</div>
<p class="note">Stuck? Text goes inside the quotes, and the quotes go inside the parentheses.</p>
"""
},
{
"slug": "variables",
"title": "Store values in variables",
"summary": "Give a value a name so you can use it again.",
"body": """
<p>A variable is a name for a value. You make one with <code>=</code>.</p>
<div class="runner"><textarea>city = "Austin"
year = 2026
print(city)
print(year)</textarea></div>

<h2>Four kinds of values</h2>
<ul>
<li><strong>Text</strong> (a string): <code>"Austin"</code></li>
<li><strong>Whole numbers</strong> (an int): <code>42</code></li>
<li><strong>Decimals</strong> (a float): <code>3.5</code></li>
<li><strong>True or False</strong> (a bool): <code>True</code></li>
</ul>
<p><code>type()</code> tells you which kind you have.</p>
<div class="runner"><textarea>print(type("Austin"))
print(type(42))
print(type(3.5))
print(type(True))</textarea></div>

<h2>Put values into a sentence</h2>
<p>Put an <code>f</code> before the quotes. Then put a variable inside curly braces.</p>
<div class="runner" data-expect="Maya is 30 years old."><textarea>name = "Maya"
age = 30
print(f"{name} is {age} years old.")</textarea></div>

<h2>Change a value</h2>
<p>A variable can change. The newest value wins.</p>
<div class="runner" data-expect="3"><textarea>score = 1
score = score + 2
print(score)</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>Set <code>price</code> to 4 and <code>count</code> to 3. Print the total. It should print <code>12</code>.</p>
<div class="runner" data-expect="12"><textarea>price = 0
count = 0
print(price * count)</textarea></div>
</div>
"""
},
{
"slug": "decisions",
"title": "Make decisions with if",
"summary": "Run code only when something is true.",
"body": """
<p>Programs often need to choose. <code>if</code> runs a block of code only when a test is true.</p>
<div class="runner"><textarea>temperature = 101
if temperature > 100:
    print("Too hot. Stay inside.")
print("Done checking.")</textarea></div>
<p>The indented line belongs to the <code>if</code>. Use four spaces. The last line is not indented, so it always runs.</p>

<h2>Comparisons</h2>
<ul>
<li><code>==</code> equal to</li>
<li><code>!=</code> not equal to</li>
<li><code>&gt;</code> and <code>&lt;</code> greater and less than</li>
<li><code>&gt;=</code> and <code>&lt;=</code> greater or equal, less or equal</li>
</ul>
<p>One <code>=</code> stores a value. Two <code>==</code> compare values.</p>

<h2>Otherwise: else and elif</h2>
<div class="runner" data-expect="B"><textarea>score = 85
if score >= 90:
    print("A")
elif score >= 80:
    print("B")
else:
    print("Keep going")</textarea></div>
<p>Python checks each test in order. It runs the first one that is true and skips the rest.</p>

<h2>Combine tests</h2>
<p><code>and</code> needs both tests to be true. <code>or</code> needs one of them.</p>
<div class="runner"><textarea>has_ticket = True
age = 15
if has_ticket and age >= 13:
    print("Come on in.")</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>Change <code>hour</code> so the program prints <code>Good morning</code>.</p>
<div class="runner" data-expect="Good morning"><textarea>hour = 18
if hour < 12:
    print("Good morning")
else:
    print("Good afternoon")</textarea></div>
</div>
"""
},
{
"slug": "loops",
"title": "Repeat work with loops",
"summary": "Let the computer do the same step many times.",
"body": """
<p>A loop repeats code. A <code>for</code> loop runs once for each item you give it.</p>
<div class="runner"><textarea>for fruit in ["apple", "banana", "cherry"]:
    print(fruit)</textarea></div>

<h2>Count with range</h2>
<p><code>range(5)</code> gives the numbers 0, 1, 2, 3, 4. It stops just before 5.</p>
<div class="runner"><textarea>for n in range(5):
    print(n)</textarea></div>
<p><code>range(1, 6)</code> starts at 1 and stops before 6.</p>

<h2>Keep a running total</h2>
<div class="runner" data-expect="15"><textarea>total = 0
for n in range(1, 6):
    total = total + n
print(total)</textarea></div>

<h2>while loops</h2>
<p>A <code>while</code> loop repeats as long as its test is true. Make sure the test turns false at some point, or it runs forever.</p>
<div class="runner"><textarea>countdown = 3
while countdown > 0:
    print(countdown)
    countdown = countdown - 1
print("Liftoff!")</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>Print the numbers 1 to 3, one per line.</p>
<div class="runner" data-expect="1\n2\n3"><textarea>for n in range(0, 0):
    print(n)</textarea></div>
</div>
"""
},
{
"slug": "lists-and-dicts",
"title": "Group data with lists and dictionaries",
"summary": "Keep many values together and look them up by name.",
"body": """
<h2>Lists keep things in order</h2>
<div class="runner"><textarea>colors = ["red", "green", "blue"]
print(colors[0])      # the first item is number 0
print(len(colors))    # how many items
colors.append("gold") # add one to the end
print(colors)</textarea></div>

<h2>Dictionaries look things up by name</h2>
<p>A dictionary pairs a key with a value. Use the key to get the value back.</p>
<div class="runner"><textarea>book = {"title": "Dune", "pages": 412, "read": False}
print(book["title"])
book["read"] = True
print(book)</textarea></div>

<h2>Loop over both</h2>
<div class="runner"><textarea>prices = {"coffee": 3, "bagel": 2, "juice": 4}
for item, price in prices.items():
    print(f"{item}: ${price}")</textarea></div>

<h2>A list of dictionaries</h2>
<p>This is how most real data looks. Each dictionary is one record.</p>
<div class="runner" data-expect="2"><textarea>people = [
    {"name": "Ana", "done": True},
    {"name": "Ben", "done": False},
    {"name": "Cai", "done": True},
]
finished = 0
for person in people:
    if person["done"]:
        finished = finished + 1
print(finished)</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>Print the price of a bagel using the dictionary. It should print <code>2</code>.</p>
<div class="runner" data-expect="2"><textarea>prices = {"coffee": 3, "bagel": 2, "juice": 4}
print(prices["coffee"])</textarea></div>
</div>
"""
},
{
"slug": "functions",
"title": "Write your own functions",
"summary": "Name a few steps once, then use them anywhere.",
"body": """
<p>A function is a named set of steps. You define it once with <code>def</code>. Then you call it as often as you like.</p>
<div class="runner"><textarea>def greet(name):
    print(f"Hi, {name}!")

greet("Ana")
greet("Ben")</textarea></div>

<h2>Send a value back with return</h2>
<p><code>return</code> hands a result back to the code that called the function.</p>
<div class="runner" data-expect="25"><textarea>def square(n):
    return n * n

result = square(5)
print(result)</textarea></div>

<h2>More than one input</h2>
<div class="runner"><textarea>def tip(bill, percent=20):
    return round(bill * percent / 100, 2)

print(tip(50))       # uses the default 20%
print(tip(50, 15))   # uses 15%</textarea></div>

<h2>Why functions help</h2>
<ul>
<li>You fix a bug in one place.</li>
<li>Your code reads like plain steps.</li>
<li>You can test each piece on its own.</li>
</ul>

<div class="check">
<h3>Check yourself</h3>
<p>Finish <code>add</code> so it returns the sum of <code>a</code> and <code>b</code>. It should print <code>10</code>.</p>
<div class="runner" data-expect="10"><textarea>def add(a, b):
    return 0

print(add(4, 6))</textarea></div>
</div>
"""
},
{
"slug": "errors",
"title": "Read errors and handle them",
"summary": "Errors are clues. Learn to read them and recover.",
"body": """
<p>Every programmer sees errors all day. The error message tells you what went wrong and on which line.</p>
<p>Run this. Read the last line of the message.</p>
<div class="runner"><textarea>numbers = [1, 2, 3]
print(numbers[5])</textarea></div>
<p><code>IndexError</code> means you asked for an item that is not there. The list only has three items.</p>

<h2>Common errors</h2>
<ul>
<li><code>SyntaxError</code>: Python cannot read the line. Look for a missing quote, colon, or parenthesis.</li>
<li><code>NameError</code>: you used a name Python has not seen. Check the spelling.</li>
<li><code>TypeError</code>: you mixed kinds of values, like text plus a number.</li>
<li><code>KeyError</code>: that key is not in the dictionary.</li>
</ul>

<h2>Recover with try and except</h2>
<p>Put risky code in <code>try</code>. If it fails, the <code>except</code> block runs instead of crashing.</p>
<div class="runner"><textarea>text = "forty"
try:
    number = int(text)
    print(number)
except ValueError:
    print(f"'{text}' is not a number. Please use digits.")</textarea></div>

<div class="check">
<h3>Check yourself</h3>
<p>This code has one bug. Fix it so it prints <code>Total: 9</code>.</p>
<div class="runner" data-expect="Total: 9"><textarea>count = 9
print(f"Total: {cuont}")</textarea></div>
</div>
"""
},
{
"slug": "json-and-apis",
"title": "Work with JSON and web data",
"summary": "Read the format that apps and AI models use to share data.",
"body": """
<p>Apps send data to each other over the web. That is what an API is: a way for one program to ask another for data. Most APIs use a format called JSON.</p>
<p>JSON looks almost exactly like Python lists and dictionaries.</p>

<h2>Turn JSON text into Python data</h2>
<div class="runner"><textarea>import json

reply = '{"city": "Austin", "temp_f": 78, "sunny": true}'
data = json.loads(reply)
print(data["city"])
print(data["temp_f"] + 2)</textarea></div>
<p><code>json.loads</code> reads JSON text. Notice JSON writes <code>true</code> in lowercase. Python turns it into <code>True</code>.</p>

<h2>Turn Python data into JSON text</h2>
<div class="runner"><textarea>import json

order = {"item": "tacos", "count": 3, "extras": ["salsa", "lime"]}
print(json.dumps(order, indent=2))</textarea></div>

<h2>Check the data before you trust it</h2>
<p>Data from the web can be missing pieces. Use <code>.get()</code> to read a key that might not be there.</p>
<div class="runner"><textarea>import json

reply = json.loads('{"name": "Ana"}')
email = reply.get("email", "no email given")
print(email)</textarea></div>
<p>This habit matters a lot when you work with AI models. A model can return JSON that looks right but is missing a field. You will build a checker for that in the <a href="{base}/learn/build-with-ai/structured-output/">structured output project</a>.</p>

<div class="check">
<h3>Check yourself</h3>
<p>Print how many items are in the <code>tags</code> list. It should print <code>3</code>.</p>
<div class="runner" data-expect="3"><textarea>import json

post = json.loads('{"title": "Hi", "tags": ["python", "ai", "web"]}')
print(post["title"])</textarea></div>
</div>
"""
},
{
"slug": "your-own-computer",
"title": "Set up Python on your own computer",
"summary": "Install Python, run a file, and get ready for real projects.",
"body": """
<p>The browser is a great place to start. Real projects run on your own computer. This lesson gets you set up.</p>

<h2>1. Install Python</h2>
<p>Go to <a href="https://www.python.org/downloads/" rel="noopener">python.org/downloads</a> and install the latest Python 3. On Windows, tick <strong>Add Python to PATH</strong> during install.</p>

<h2>2. Open a terminal</h2>
<ul>
<li><strong>Mac:</strong> open the Terminal app.</li>
<li><strong>Windows:</strong> open PowerShell.</li>
<li><strong>Linux:</strong> open your terminal.</li>
</ul>
<p>Type this and press Enter. You should see a version number.</p>
<pre><code>python3 --version</code></pre>
<p>On Windows, use <code>python --version</code>.</p>

<h2>3. Get a code editor</h2>
<p><a href="https://code.visualstudio.com/" rel="noopener">Visual Studio Code</a> is free and works on every computer.</p>

<h2>4. Run a file</h2>
<p>Make a folder called <code>coding</code>. Inside it, save a file called <code>hello.py</code> with this line:</p>
<pre><code>print("Hello from my own computer!")</code></pre>
<p>In the terminal, go to that folder and run it:</p>
<pre><code>cd coding
python3 hello.py</code></pre>

<h2>5. Keep secrets out of your code</h2>
<p>AI projects use API keys. Treat a key like a password. Keep it in an environment variable, and never paste it into a file you share.</p>
<pre><code>export MY_API_KEY="paste-key-here"   # Mac and Linux
python3 -c "import os; print('key is set' if os.environ.get('MY_API_KEY') else 'no key')"</code></pre>

<h2>6. Run the project tests</h2>
<p>Every AustIn Coding Academy project comes with a starter folder and tests. After you unzip one, run:</p>
<pre><code>python3 -m unittest discover -s tests -v</code></pre>
<p>Green means pass. Red means the test found something to fix.</p>

<div class="check">
<h3>You're ready</h3>
<p>You can now write and run Python. Next, build real AI tools in <a href="{base}/learn/build-with-ai/">Build with AI</a>.</p>
</div>
"""
},
]
