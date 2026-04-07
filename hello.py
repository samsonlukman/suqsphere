#OOP object oriented programming

class Person:
    def __init__(self, name, age):
        self.name = name
        self.age = age
    
    #validate name and age
    def validate_name(self):
        if not self.name:
            raise ValueError("Name is required")
        return self.name

    def validate_age(self):
        if not self.age:
            raise ValueError("Age is required")
        return self.age

    def get_person(self):
        return f"HI {self.name}, You are {self.age} years old."
    
    def __str__(self): #returns a string representation of the object
        return f"Person(name={self.name}, age={self.age})"


human = Person("John", 20)
print(human)