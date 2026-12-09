import { createDocumentResource } from 'frappe-ui'
import { reactive, ref } from 'vue'

const DEFAULT_FAVICON = '/assets/crm/images/smrikaam-logo-symbol.png?v=2'

const settings = ref({})
const brand = reactive({
  favicon: DEFAULT_FAVICON,
})

const _settings = createDocumentResource({
  doctype: 'FCRM Settings',
  name: 'FCRM Settings',
  onSuccess: (data) => {
    settings.value = data
    getSettings().setupBrand()
    return data
  },
})

export function getSettings() {
  function setupBrand() {
    brand.name = settings.value?.brand_name
    brand.logo = settings.value?.brand_logo
    brand.favicon = settings.value?.favicon || DEFAULT_FAVICON
  }

  return {
    _settings,
    settings,
    brand,
    setupBrand,
  }
}
