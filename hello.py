students = []

while len(students) < 3:
    name = input("Enter student name: ")
    students.append(name)

    for student in students:
        print("Hello", student)