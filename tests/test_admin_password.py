from tests.conftest import csrf_from


def test_cambio_contrasena_revoca_sesion(admin_client, client):
    html = admin_client.get("/admin").text
    response = admin_client.post(
        "/admin/password",
        data={
            "current_password": "clave-segura-1",
            "new_password": "otra-clave-segura-1",
            "repeat_password": "otra-clave-segura-1",
            "csrf_token": csrf_from(html),
        },
    )
    assert response.status_code == 303
    assert admin_client.get("/admin").status_code == 303
