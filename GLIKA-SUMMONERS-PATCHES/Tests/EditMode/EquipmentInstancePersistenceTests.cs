using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using NUnit.Framework;
using UnityEngine;

namespace Glika.Summoners.Tests
{
    public sealed class EquipmentInstancePersistenceTests
    {
        private Type campaignType;
        private Type saveType;
        private Type inventoryType;
        private Type equippedType;
        private FieldInfo currentField;
        private FieldInfo blockedField;
        private object originalCurrent;
        private object originalBlocked;
        private readonly Dictionary<string, byte[]> originalFiles = new Dictionary<string, byte[]>();
        private readonly HashSet<string> originallyExisting = new HashSet<string>();
        private string savePath;

        [SetUp]
        public void SetUp()
        {
            originalFiles.Clear();
            originallyExisting.Clear();
            campaignType = FindRuntimeType("CampaignProgress");
            saveType = FindRuntimeType("CampaignSaveData");
            inventoryType = FindRuntimeType("InventoryItemData");
            equippedType = FindRuntimeType("EquippedItemData");
            currentField = campaignType.GetField("current", BindingFlags.Static | BindingFlags.NonPublic);
            blockedField = campaignType.GetField("saveBlocked", BindingFlags.Static | BindingFlags.NonPublic);
            Assert.That(currentField, Is.Not.Null, "CampaignProgress.current test seam was not found.");
            Assert.That(blockedField, Is.Not.Null, "CampaignProgress.saveBlocked test seam was not found.");

            originalCurrent = currentField.GetValue(null);
            originalBlocked = blockedField.GetValue(null);
            var fileNameField = campaignType.GetField("SaveFileName", BindingFlags.Static | BindingFlags.NonPublic);
            string fileName = fileNameField != null ? (string)fileNameField.GetRawConstantValue() : "glika_campaign_save.json";
            savePath = Path.Combine(Application.persistentDataPath, fileName);
            CaptureFile(savePath);
            CaptureFile(savePath + ".bak");
            CaptureFile(savePath + ".tmp");

            blockedField.SetValue(null, false);
            currentField.SetValue(null, CreateSave(new Dictionary<string, int>
            {
                ["MATRIX_CORE"] = 2,
                ["EMERALD_CLOAK"] = 1
            }));
        }

        [TearDown]
        public void TearDown()
        {
            if (currentField != null) currentField.SetValue(null, originalCurrent);
            if (blockedField != null && originalBlocked != null) blockedField.SetValue(null, originalBlocked);
            if (!string.IsNullOrEmpty(savePath))
            {
                RestoreFile(savePath);
                RestoreFile(savePath + ".bak");
                RestoreFile(savePath + ".tmp");
            }
        }

        [Test]
        public void DuplicateCreatureInstancesKeepDifferentEquipmentAfterReload()
        {
            Assert.That(Equip("copy-a", "IGNIS", "MATRIX_CORE"), Is.True);
            Assert.That(Equip("copy-b", "IGNIS", "EMERALD_CLOAK"), Is.True);
            Assert.That(EquippedId("copy-a"), Is.EqualTo("MATRIX_CORE"));
            Assert.That(EquippedId("copy-b"), Is.EqualTo("EMERALD_CLOAK"));

            // Simulate a process restart: discard the static cache and reload the JSON.
            currentField.SetValue(null, null);
            blockedField.SetValue(null, false);

            Assert.That(EquippedId("copy-a"), Is.EqualTo("MATRIX_CORE"));
            Assert.That(EquippedId("copy-b"), Is.EqualTo("EMERALD_CLOAK"));
        }

        [Test]
        public void SameItemCannotBeEquippedOnTwoInstancesAndUnequipReturnsIt()
        {
            Assert.That(Equip("copy-a", "IGNIS", "MATRIX_CORE"), Is.True);
            Assert.That(Equip("copy-b", "IGNIS", "MATRIX_CORE"), Is.False);
            Assert.That(InventoryQuantity("MATRIX_CORE"), Is.EqualTo(1));
            Assert.That(Equip("copy-b", "IGNIS", "EMERALD_CLOAK"), Is.True);

            Assert.That(Unequip("copy-a"), Is.True);
            Assert.That(EquippedId("copy-a"), Is.Null);
            Assert.That(EquippedId("copy-b"), Is.EqualTo("EMERALD_CLOAK"));
            Assert.That(InventoryQuantity("MATRIX_CORE"), Is.EqualTo(2));
        }

        [Test]
        public void LegacyEquipmentApiCannotReadOrReplaceInstanceBoundEquipment()
        {
            var rows = Array.CreateInstance(equippedType, 1);
            object instanceRow = Activator.CreateInstance(equippedType);
            SetField(instanceRow, "CreatureId", "IGNIS");
            SetField(instanceRow, "InstanceId", "copy-a");
            SetField(instanceRow, "ItemId", "MATRIX_CORE");
            rows.SetValue(instanceRow, 0);
            SetField(currentField.GetValue(null), "EquippedItems", rows);

            Assert.That(Invoke("GetEquippedEquipment", "IGNIS"), Is.Null,
                "Legacy starter lookup must not expose a summoned copy's equipment.");
            Assert.That(Invoke("EquipEquipment", "IGNIS", "MATRIX_CORE"), Is.False,
                "Legacy API must not duplicate an item already owned by a summoned instance.");
            Assert.That(Invoke("EquipEquipment", "IGNIS", "EMERALD_CLOAK"), Is.True,
                "Legacy starter equipment should remain usable independently.");

            var savedRows = (Array)currentField.GetValue(null).GetType()
                .GetField("EquippedItems").GetValue(currentField.GetValue(null));
            object savedInstance = savedRows.Cast<object>().First(x =>
                (string)x.GetType().GetField("InstanceId").GetValue(x) == "copy-a");
            Assert.That((string)savedInstance.GetType().GetField("ItemId").GetValue(savedInstance),
                Is.EqualTo("MATRIX_CORE"), "Legacy equip operation changed the summoned copy's item.");
            Assert.That(Invoke("GetEquippedEquipment", "IGNIS"), Is.Not.Null);
        }

        [Test]
        public void LegacyCreatureBoundEquipmentMigratesToFirstStableInstance()
        {
            var legacy = Array.CreateInstance(equippedType, 1);
            object row = Activator.CreateInstance(equippedType);
            SetField(row, "CreatureId", "IGNIS");
            SetField(row, "ItemId", "MATRIX_CORE");
            legacy.SetValue(row, 0);
            SetField(currentField.GetValue(null), "EquippedItems", legacy);

            var method = campaignType.GetMethod("MigrateLegacyEquipmentToInstances", BindingFlags.Public | BindingFlags.Static);
            Assert.That(method, Is.Not.Null);
            bool migrated = (bool)method.Invoke(null, new object[]
            {
                new[] { "IGNIS", "IGNIS" },
                new[] { "copy-a", "copy-b" }
            });

            Assert.That(migrated, Is.True);
            Assert.That(EquippedId("copy-a"), Is.EqualTo("MATRIX_CORE"));
            Assert.That(EquippedId("copy-b"), Is.Null);
        }

        private object CreateSave(Dictionary<string, int> quantities)
        {
            object save = Activator.CreateInstance(saveType);
            var inventory = Array.CreateInstance(inventoryType, quantities.Count);
            int index = 0;
            foreach (var pair in quantities)
            {
                object item = Activator.CreateInstance(inventoryType);
                SetField(item, "ItemId", pair.Key);
                SetField(item, "Quantity", pair.Value);
                inventory.SetValue(item, index++);
            }
            SetField(save, "Inventory", inventory);
            SetField(save, "EquippedItems", Array.CreateInstance(equippedType, 0));
            SetField(save, "SaveVersion", 5);
            return save;
        }

        private bool Equip(string instanceId, string creatureId, string itemId) =>
            (bool)Invoke("EquipEquipmentForInstance", instanceId, creatureId, itemId);

        private bool Unequip(string instanceId) =>
            (bool)Invoke("UnequipEquipmentForInstance", instanceId);

        private string EquippedId(string instanceId)
        {
            object definition = Invoke("GetEquippedEquipmentForInstance", instanceId);
            return definition == null ? null : (string)definition.GetType().GetField("Id").GetValue(definition);
        }

        private int InventoryQuantity(string itemId) => (int)Invoke("GetInventoryQuantity", itemId);

        private object Invoke(string method, params object[] args) =>
            campaignType.GetMethod(method, BindingFlags.Public | BindingFlags.Static).Invoke(null, args);

        private static Type FindRuntimeType(string shortName)
        {
            string fullName = "Glika.Summoners." + shortName;
            Type type = AppDomain.CurrentDomain.GetAssemblies()
                .Select(assembly => assembly.GetType(fullName, false))
                .FirstOrDefault(candidate => candidate != null);
            Assert.That(type, Is.Not.Null, "Runtime type not loaded: " + fullName);
            return type;
        }

        private static void SetField(object target, string fieldName, object value)
        {
            var field = target.GetType().GetField(fieldName, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic);
            Assert.That(field, Is.Not.Null, "Field not found: " + fieldName);
            field.SetValue(target, value);
        }

        private void CaptureFile(string path)
        {
            if (!File.Exists(path)) return;
            originallyExisting.Add(path);
            originalFiles[path] = File.ReadAllBytes(path);
        }

        private void RestoreFile(string path)
        {
            if (originallyExisting.Contains(path))
            {
                Directory.CreateDirectory(Path.GetDirectoryName(path));
                File.WriteAllBytes(path, originalFiles[path]);
            }
            else if (File.Exists(path)) File.Delete(path);
        }
    }
}
