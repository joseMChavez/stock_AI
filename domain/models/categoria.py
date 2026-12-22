class Categoria:
    def __init__(self, id:int, nome:str) -> None:
       self._id=id
       self._nome=nome

    @property
    def id(self)->int:
        return self._id
    @id.setter
    def id(self,id:int)->None:
        if(not isinstance(id,int)):
            raise TypeError('id non e un numero entero')
        if(id<=0):
            raise ValueError('Id non puo essere menore di 1.')
        self._id=id
    @property
    def nome(self)->str:
        return self._nome

    @nome.setter
    def nome(self,nome:str)->None:
        if(nome is None):
            raise ValueError('nome non deve essere null')
        self._nome=nome.strip().title()