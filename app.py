import os

from bson.objectid import ObjectId
from dotenv import load_dotenv
from flask import Flask, flash, redirect, render_template, request, url_for
from pymongo import MongoClient
from pymongo.errors import PyMongoError


load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")

MONGO_URI = os.getenv("MONGO_URI")
if not MONGO_URI:
    raise RuntimeError("MONGO_URI no esta configurada en el archivo .env")

mongo_client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
db = mongo_client["ComercioTech"]
clientes_collection = db["clientes"]


def preparar_cliente(datos):
    return {
        "nombre": datos.get("nombre", "").strip(),
        "correo": datos.get("correo", "").strip(),
        "telefono": datos.get("telefono", "").strip(),
    }


def validar_cliente(cliente):
    errores = []
    if not cliente["nombre"]:
        errores.append("El nombre es obligatorio.")
    if not cliente["correo"]:
        errores.append("El correo electronico es obligatorio.")
    if not cliente["telefono"]:
        errores.append("El telefono es obligatorio.")
    return errores


def obtener_clientes():
    return list(clientes_collection.find().sort("nombre", 1))


@app.route("/", methods=["GET", "POST"])
def index():
    form_values = {"nombre": "", "correo": "", "telefono": ""}

    if request.method == "POST":
        form_values = preparar_cliente(request.form)
        errores = validar_cliente(form_values)

        if errores:
            for error in errores:
                flash(error, "danger")
        else:
            try:
                clientes_collection.insert_one(form_values)
                flash("Cliente creado correctamente.", "success")
                return redirect(url_for("index"))
            except PyMongoError:
                flash("No fue posible crear el cliente.", "danger")

    clientes = []
    try:
        clientes = obtener_clientes()
    except PyMongoError:
        flash("No fue posible cargar la lista de clientes.", "danger")

    return render_template("index.html", clientes=clientes, form_values=form_values)


@app.route("/editar/<cliente_id>", methods=["GET", "POST"])
def editar_cliente(cliente_id):
    if not ObjectId.is_valid(cliente_id):
        flash("El identificador del cliente no es valido.", "danger")
        return redirect(url_for("index"))

    cliente = clientes_collection.find_one({"_id": ObjectId(cliente_id)})

    if not cliente:
        flash("Cliente no encontrado.", "danger")
        return redirect(url_for("index"))

    if request.method == "POST":
        form_values = preparar_cliente(request.form)
        errores = validar_cliente(form_values)

        if errores:
            for error in errores:
                flash(error, "danger")
            cliente = {**cliente, **form_values}
        else:
            try:
                clientes_collection.update_one(
                    {"_id": cliente["_id"]},
                    {"$set": form_values},
                )
                flash("Cliente actualizado correctamente.", "success")
                return redirect(url_for("index"))
            except PyMongoError:
                flash("No fue posible actualizar el cliente.", "danger")
                cliente = {**cliente, **form_values}

    return render_template("edit.html", cliente=cliente)


@app.route("/eliminar/<cliente_id>", methods=["POST"])
def eliminar_cliente(cliente_id):
    if not ObjectId.is_valid(cliente_id):
        flash("El identificador del cliente no es valido.", "danger")
        return redirect(url_for("index"))

    resultado = clientes_collection.delete_one({"_id": ObjectId(cliente_id)})

    if resultado.deleted_count == 0:
        flash("Cliente no encontrado.", "danger")
    else:
        flash("Cliente eliminado correctamente.", "success")

    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)