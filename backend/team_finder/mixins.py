from .constants import PAGE_SIZE


class PaginationMixin:
    """Добавляет страницу в контекст, сохраняя полную выборку каталога."""

    paginate_by = PAGE_SIZE

    def paginate_queryset(self, queryset, page_size):
        """При ошибке возвращает первую или последнюю страницу."""
        paginator = self.get_paginator(queryset, page_size)
        page = paginator.get_page(self.request.GET.get(self.page_kwarg))
        return paginator, page, page.object_list, page.has_other_pages()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context[self.context_object_name] = self.object_list
        return context
