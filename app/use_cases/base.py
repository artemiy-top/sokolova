from app.domain.interfaces.unit_of_work import IUnitOfWork


class BaseUseCase:
    def __init__(self, uow: IUnitOfWork):
        self.uow = uow
